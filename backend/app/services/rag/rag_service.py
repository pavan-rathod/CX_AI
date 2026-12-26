"""
RAGService - knowledge-base retrieval and answer generation.

Every tier is optional and degrades gracefully, so the Agent Copilot works on a laptop:
    retrieval  : ChromaDB + sentence-transformers (RAG_USE_VECTOR_DB=true)  ->  keyword search over KnowledgeBaseDoc.content
    generation : Ollama / Llama 3 (USE_OLLAMA=true)                         ->  rule-based playbook driven by the NLP analysis
"""
import logging
import re

from flask import current_app

logger = logging.getLogger(__name__)

_STOPWORDS = {
    "the", "and", "for", "are", "but", "not", "you", "your", "with", "this", "that", "have", "has", "had", "was",
    "were", "will", "from", "they", "their", "what", "when", "where", "which", "who", "how", "can", "could",
    "would", "should", "about", "into", "than", "then", "there", "been", "being", "just", "also", "very", "its",
    "our", "out", "all", "any", "get", "got", "one", "two", "after", "before", "over", "again", "still",
}


def _tokenize(text: str):
    return [t for t in re.findall(r"[a-z0-9]+", (text or "").lower()) if len(t) > 2 and t not in _STOPWORDS]


def split_text(text: str, chunk_size: int = 500, overlap: int = 50) -> list:
    """Split text into ~chunk_size character chunks, preferring paragraph / sentence boundaries."""
    text = (text or "").strip()
    if not text:
        return []
    chunks, start = [], 0
    while start < len(text):
        end = min(len(text), start + chunk_size)
        if end < len(text):
            boundary = max(text.rfind("\n\n", start, end), text.rfind(". ", start, end))
            if boundary > start + chunk_size // 2:
                end = boundary + 1
        chunks.append(text[start:end].strip())
        if end >= len(text):
            break
        start = max(end - overlap, start + 1)
    return [c for c in chunks if c]


# ----------------------------------------------------------------------------
# Rule-based playbook (used when no LLM is available)
# ----------------------------------------------------------------------------
_PLAYBOOK = {
    "Payments": (
        ["Locate the transaction reference in the payment gateway and confirm its final status.",
         "If the amount was debited but the payment or order failed, raise an automatic reversal request.",
         "Send the customer the reversal reference and confirm the money returns to the original payment method."],
        "3-5 business days"),
    "Billing": (
        ["Review the invoice, subscription and refund history on the customer's account.",
         "Correct any billing data error, or approve the refund according to the refund policy.",
         "Send the customer an updated invoice or a refund confirmation."],
        "5-7 business days"),
    "Logistics": (
        ["Check the order and courier tracking status and find where the shipment is stuck.",
         "Arrange a replacement or re-delivery, or schedule a pick-up if the wrong item was delivered.",
         "Share the new tracking details and a firm delivery date with the customer."],
        "2-4 business days"),
    "IT/Security": (
        ["Verify the customer's identity, then check the account for lockouts or suspicious activity.",
         "Reset access (password / OTP / unlock), or escalate the defect to engineering with logs and reproduction steps.",
         "Confirm the fix with the customer and recommend updating to the latest app version."],
        "4-24 hours"),
    "Customer Support": (
        ["Acknowledge the delay and assign a named agent who owns the case.",
         "Review the full contact history so the customer does not have to repeat themselves.",
         "Call or message the customer with a concrete update and a next-contact time."],
        "within 24 hours"),
    "Product Quality": (
        ["Collect photos and order details and confirm the defect.",
         "Offer a replacement or refund under the warranty policy and arrange a free pick-up.",
         "Log the defect with the quality team so the batch can be investigated."],
        "3-5 business days"),
}


def build_template_resolution(complaint: str, mode: str = "resolution", hits=None) -> str:
    """Playbook-based answer driven by the NLP analysis (department, root cause, emotion)."""
    from app.services.nlp import analyze_text

    analysis = analyze_text(complaint)
    label = analysis.get("sentiment_label")
    emotion = analysis.get("emotion")
    department = analysis.get("department") or "Customer Support"
    root_cause = analysis.get("root_cause") or "General inquiry"
    severity = analysis.get("severity") or "MEDIUM"

    if label == "POSITIVE":
        return ("Thank you for the kind words! We are glad the experience was a good one. "
                "Please share the feedback with the team - it genuinely helps us keep improving.")

    if emotion in ("anger", "frustration"):
        empathy = "I'm sorry for the trouble this has caused, and I understand how frustrating it is."
    elif emotion == "disappointment":
        empathy = "I'm sorry we fell short of your expectations."
    else:
        empathy = "Thank you for getting in touch."

    steps, timeline = _PLAYBOOK.get(department, _PLAYBOOK["Customer Support"])
    numbered = "\n".join(f"{i}. {s}" for i, s in enumerate(steps, 1))
    titles = sorted({h["metadata"].get("title") for h in (hits or []) if h.get("metadata", {}).get("title")})

    if mode == "agent_reply":
        return (
            f"Hi,\n\n{empathy} I've looked into this and it appears to be related to: {root_cause.lower()}.\n\n"
            f"Here is what we are doing next:\n{numbered}\n\n"
            f"You can expect an update or resolution within {timeline}. "
            "Please reply to this message if anything changes in the meantime.\n\n"
            "Kind regards,\nCustomer Support Team"
        )

    text = (
        f"{empathy}\n\nIssue: {root_cause}  |  Department: {department}  |  Severity: {severity}\n\n"
        f"Recommended resolution steps:\n{numbered}\n\nEstimated timeline: {timeline}"
    )
    if titles:
        text += "\n\nRelated knowledge base articles: " + ", ".join(titles)
    return text


# ----------------------------------------------------------------------------
# Service
# ----------------------------------------------------------------------------
class RAGService:
    def __init__(self):
        cfg = current_app.config
        self._vector = False
        if cfg.get("RAG_USE_VECTOR_DB"):
            try:
                import chromadb  # pip install -r requirements-ml.txt
                from sentence_transformers import SentenceTransformer

                self._embedder = SentenceTransformer(cfg["NLP_EMBEDDING_MODEL"])
                client = chromadb.HttpClient(host=cfg["CHROMA_HOST"], port=cfg["CHROMA_PORT"])
                self._collection = client.get_or_create_collection(cfg["CHROMA_COLLECTION_NAME"])
                self._vector = True
                logger.info("RAGService: ChromaDB vector search enabled")
            except Exception as exc:
                logger.warning("RAGService: vector DB unavailable, using keyword search (%s)", exc)

    # ---- ingestion ----------------------------------------------------------
    def ingest_document(self, content: str, doc_id: str, doc_type: str) -> int:
        """Chunk a document (and embed it when ChromaDB is on). Returns the chunk count."""
        chunks = split_text(content)
        if self._vector and chunks:
            self._collection.add(
                ids=[f"{doc_id}-{i}" for i in range(len(chunks))],
                documents=chunks,
                embeddings=self._embedder.encode(chunks).tolist(),
                metadatas=[{"doc_id": doc_id, "doc_type": doc_type, "chunk": i} for i in range(len(chunks))],
            )
        return len(chunks)

    # ---- retrieval ----------------------------------------------------------
    def find_similar(self, query: str, n: int = 5, tenant_id=None) -> list:
        if self._vector:
            try:
                return self._vector_search(query, n)
            except Exception as exc:
                logger.warning("Vector search failed, falling back to keyword search: %s", exc)
        return self._keyword_search(query, n, tenant_id)

    def _vector_search(self, query: str, n: int) -> list:
        res = self._collection.query(query_embeddings=self._embedder.encode([query]).tolist(), n_results=n)
        docs = (res.get("documents") or [[]])[0]
        metas = (res.get("metadatas") or [[]])[0]
        dists = (res.get("distances") or [[]])[0]
        return [{"content": d, "metadata": m or {}, "distance": round(float(x), 4)} for d, m, x in zip(docs, metas, dists)]

    def _keyword_search(self, query: str, n: int, tenant_id=None) -> list:
        from app.models.knowledge_base import KnowledgeBaseDoc

        q_tokens = set(_tokenize(query))
        if not q_tokens:
            return []
        docs = KnowledgeBaseDoc.query.filter_by(is_active=True)
        if tenant_id:
            docs = docs.filter(KnowledgeBaseDoc.tenant_id == tenant_id)
        results = []
        for doc in docs.all():
            for chunk in split_text(doc.content or ""):
                c_tokens = set(_tokenize(chunk))
                overlap = q_tokens & c_tokens
                if not overlap:
                    continue
                score = len(overlap) / ((len(q_tokens) * len(c_tokens)) ** 0.5)
                results.append({
                    "content": chunk,
                    "metadata": {"doc_id": doc.doc_id, "title": doc.title, "doc_type": doc.doc_type},
                    "distance": round(1 - min(score, 1.0), 4),
                })
        results.sort(key=lambda r: r["distance"])
        return results[:n]

    # ---- generation ---------------------------------------------------------
    def retrieve_and_generate(self, complaint: str, mode: str = "resolution", tenant_id=None) -> dict:
        hits = self.find_similar(complaint, n=3, tenant_id=tenant_id)
        context = "\n\n".join(h["content"] for h in hits)
        sources = sorted({h["metadata"].get("title") or h["metadata"].get("doc_id") for h in hits if h.get("metadata")} - {None})

        text, generated_by = None, "playbook"
        if current_app.config.get("USE_OLLAMA"):
            try:
                text = self._call_llm(complaint, context, mode)
                generated_by = current_app.config["OLLAMA_MODEL"]
            except Exception as exc:
                logger.warning("Ollama unavailable, using playbook answer: %s", exc)
        if not text:
            text = build_template_resolution(complaint, mode, hits)
        return {"resolution": text, "context_used": bool(context), "mode": mode, "sources": sources, "generated_by": generated_by}

    @staticmethod
    def _call_llm(complaint: str, context: str, mode: str) -> str:
        import requests

        cfg = current_app.config
        system = ("You are an expert customer-support assistant. Use the knowledge-base context to give an accurate, "
                  "empathetic, actionable answer. If the context does not cover the issue, say so and suggest escalation.")
        task = ("Write a short, polite reply the support agent can send to the customer."
                if mode == "agent_reply" else
                "Give a clear root-cause summary, numbered resolution steps and an estimated timeline.")
        prompt = f"{system}\n\nKnowledge base context:\n{context or '(none found)'}\n\nCustomer complaint:\n{complaint}\n\n{task}"
        resp = requests.post(
            f"{cfg['OLLAMA_BASE_URL'].rstrip('/')}/api/generate",
            json={"model": cfg["OLLAMA_MODEL"], "prompt": prompt, "stream": False,
                  "options": {"temperature": cfg["LLM_TEMPERATURE"], "num_predict": cfg["LLM_MAX_TOKENS"]}},
            timeout=cfg["OLLAMA_TIMEOUT"],
        )
        resp.raise_for_status()
        return (resp.json().get("response") or "").strip()


_service = None


def get_rag_service() -> RAGService:
    """Process-wide singleton (loading embedding models per request would be very slow)."""
    global _service
    if _service is None:
        _service = RAGService()
    return _service
