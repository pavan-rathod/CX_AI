# ----------------------------------
# MODULE 3 - ROOT CAUSE ENGINE
# ----------------------------------

"""
Module 3 - Root Cause Analysis Engine.

Pipeline:
    1. Named Entity Recognition (spaCy) - extract products, orgs, money, dates
    2. Aspect-Based Sentiment (keyword proximity) - which aspect is negative 
    3. Topic Modeling (LDA via sklearn) - discover latent complaint topics
    4. Intent Detection (rule + embedding) - complaint / query / feedback / praise
    5. Department inference (keyword mapping) - route to correct team 
    6. Severity scoring (keyword + entity signals)

Output schema:
    {
        "root_cause": str,
        "product_mentioned": str | None,
        "department": str,
        "severity": "LOW" | "MEDIUM" | "HIGH" | "CRITICAL",
        "intent": str,
        "entities": [["text", "LABEL"], ...],
        "topics": [{"topic": str, "keywords": [...], "weight": float}],
        "aspects": [{"aspect": str, "sentiment": str, "phrase": str}],
        "confidence": float,
    }
"""

import re 
import logging
from collections import defaultdict
from utils.model_loader import registry
from utils.text_cleaner import truncate

logger = logging.getLogger(__name__)

# --- Department keyword routing ---
_DEPT_KEYWORDS = {
    "Payments": ["payment","pay","paid","charge","deducted","transaction","billing","invoice","receipt","overcharged","double charge"],
    "Logistics": ["delivery","shipping","courier","dispatch","delay","late","tracking","package","arrived","damaged","missing"],
    "IT/Security": ["login","password","account","locked","hack","otp","2fa","access","verification","security","breach","session"],
    "Customer Support": ["agent","support","response","wait","hold","rude","ignored","ticket","callback","no reply","escalate"],
    "Billing": ["refund","credit","overcharge","bill","statement","emi","installment","instalment","balance","due","subscription"],
    "Product": ["feature","bug","crash","update","app","software","version","broken","not working","glitch","error","slow"],
    "Logistics": ["return","replacement","exchange","warranty"],
}

# --- Severity signal words -------
_CRITICAL_KW = {"fraud","scam","illegal","stolen","unauthorised","unauthorized","lawsuit","legal","police","charged","multiple","lost money"}
_HIGH_KW = {"failed","urgent","immediately","asap","critical","deducted","blocked","suspended","emergency","losing","losing","cannot access"}
_MEDIUM_KW = {"disappointed","issue","problem","error","bug","delay","wrong","incorrect","broken","not working"}

# --- Intent patterns -------------
_INTENT_PATTERNS = {
    "complaint": [r"\\b(fail|broke|wrong|bad|error|issue|problem|terrible|awful|worst)\\b"],
    "refund_request": [r"\\b(refund|return|money back|reimburse|credit)\\b"],
    "inquiry": [r"\\b(how|when|where|what|why|can you|please tell|i want to know)\\b"],
    "escalation": [r"\\b(escalate|manager|supervisor|legal|sue|report)\\b"],
    "praise": [r"\\b(great|excellent|amazing|love|happy|best|fantastic|worderful)\\b"],
}

# --- Product / Service entity seeds --
_PRODUCT_KW = ["app","website","portal","card","account","subscription","plan","service","product","feature","dashboard","platform","api"]

# --- Topic labels (for LDA topics -> human-readable names) ------
_TOPIC_LABELS = {
    0: "Payment & Billing Issues",
    1: "Delivery & Logistics",
    2: "Account & Access Problems",
    3: "Product Quality & Bugs",
    4: "Customer Support Experience",
    5: "Refund & Cancellation",
}

class RootCauseEngine:
    """
    Full root cause analysis pipeline for a single piece of feedback text.
    Requires spaCy model to be loaded in the registry.
    """

    def __init__(self):
        self._nlp = None 
        self._load()
    
    def _load(self):
        self._nlp = registry.get("spacy")
        if self._nlp:
            logger.debug("RootCauseEngine: spaCy model ready")
        else:
            logger.warning("RootCauseEngine: spaCy not in registry - limited NER mode")

    # --- Public API -------------
    def analyze(self, text: str) -> dict:
        if not text:
            return self._empty_result()
        if self._nlp is None:
            self._load()

        text = truncate(text.strip(), 1024)

        entities = self._extract_entities(text)
        dept = self._infer_department(text)
        severity = self._calculate_severity(text)
        intent = self._detect_intent(text)
        product = self._extract_product(text, entities)
        root = self._summarise_root_cause(text, dept, intent)
        aspects = self._extract_aspects(text)
        topics = self._extract_topics([text])

        return {
            "root_cause": root,
            "product_mentioned": product,
            "department": dept,
            "severity": severity,
            "intent": intent,
            "entities": entities,
            "topics": topics,
            "aspects": aspects,
            "confidence": self._confidence_score(text, entities, dept),
        }
    
    def batch_analyze(self, texts: list[str]) -> list[dict]:
        results = []
        for text in texts:
            results.append(self.analyze(text))
        return results
    
    # -- NER ----------------------
    def _extract_entities(self, text: str) -> list:
        if not self._nlp:
            return self._regex_entities(text)
        try:
            doc = self._nlp(text[:1024])
            return [
                [ent.text, ent.label_]
                for ent in doc.ents
                if ent.label_ in {"ORG","PRODUCT","MONEY","DATE","TIME","PERSON","GPE","EVENT","FAC"}
            ]
        except Exception as exc:
            logger.error("NER failed: %s", exc)
            return self._regex_entities(text)
        
    @staticmethod
    def _regex_entities(text: str) -> list:
        """Minimal regex-based entity extraction when spaCy is unavailable."""
        entities = []
        # Money amounts
        for m in re.finditer(r"\\$[\\d,]+(?:\\.\\d{2})?|[\\d,]+(?:\\.\\d{2})?\\s*(?:USD|INR|EUR|GBP)", text):
            entities.append([m.group(), "MONEY"])
        # Dates
        for m in re.finditer(r"\\b(?:\\d{1,2}[/-]\\d{1,2}[/-]\\d{2,4}|\\d+ (?:days?|weeks?|months?))\\b", text, re.I):
            entities.append([m.group(), "DATE"])
        return entities
    
    # --- Department inference ----
    @staticmethod
    def _infer_department(text: str) -> str:
        lower = text.lower()
        scores = defaultdict(int)
        for dept, kws in _DEPT_KEYWORDS.items():
            for kw in kws:
                if kw in lower:
                    scores[dept] += 1
        
        if not scores:
            return "Customer Support"
        return max(scores, key=scores.get)
    
    # --- Severity ----------------
    @staticmethod
    def _calculate_severity(text: str) -> str:
        lower = text.lower()
        if any(kw in lower for kw in _CRITICAL_KW): return "CRITICAL"
        if any(kw in lower for kw in _HIGH_KW): return "HIGH"
        if any(kw in lower for kw in _MEDIUM_KW): return "MEDIUM"
        return "LOW"
    
    # --- Intent detection ----------
    @staticmethod
    def _detect_intent(text: str) -> str:
        lower = text.lower()
        for intent, patterns in _INTENT_PATTERNS.items():
            for pattern in patterns:
                if re.search(pattern, lower):
                    return intent
        return "general_feedback"
    
    # --- Product extraction ------
    @staticmethod
    def _extract_product(text: str, entities: list) -> str | None:
        # First try NER PRODUCT entities
        products = [e[0] for e in entities if e[1] == "PRODUCT"]
        if products:
            return products[0]
        
        # Fallback: keyword proximity
        lower = text.lower()
        for kw in _PRODUCT_KW:
            if kw in lower:
                # Find the word before the keyword to capture "mobile app", "credit card"
                match = re.search(rf"(\\w+\\s+)?{kw}", lower)
                if match:
                    return match.group().strip().title()
        return None
    
    # --- Root cause summary ------
    @staticmethod
    def _summarise_root_cause(text: str, dept: str, intent: str) -> str: 
        intent_desc = {
            "complaint": "Service Failure",
            "refund_request": "Refund/Cancellation Request",
            "inquiry": "Customer Inquiry",
            "escalation": "Escalation Request",
            "praise": "Positive Feedback",
            "general_feedback": "General Feedback",
        }.get(intent, "Unknown Issue")
        return f"{dept} - {intent_desc}"
    
    # --- Aspect-Based Sentiment ---
    @staticmethod
    def _extract_aspects(text: str) -> list:
        """
        Rule-based ABSA: look for (aspect noun) + (sentiment adjective) pairs within a 5-word window.
        """
        aspects_map = {
            "delivery": ["late","slow","delayed","missing","damaged"],
            "payment": ["failed","declined","deducted","wrong","double"],
            "support": ["rude","slow","unhelpful","no response","ignored"],
            "app": ["crash","slow","broken","error","buggy","not working"],
            "product": ["broken","poor","defective","damaged","wrong"],
            "refund": ["delayed","not processed","pending","rejected"],
            "account": ["locked","blocked","suspended","hacked","inaccessible"],
        }
        lower = text.lower()
        results = []
        for aspect, neg_words in aspects_map.items():
            if aspect not in lower:
                continue
            for nw in neg_words:
                if nw in lower:
                    # Check proximity (within 50 chars)
                    ai = lower.find(aspect)
                    ni = lower.find(nw)
                    if abs(ai - ni) <= 60:
                        phrase = text[max(0,min(ai,ni)-5):max(ai,ni)+len(nw)+5].strip()
                        results.append({
                            "aspect": aspect,
                            "sentiment": "NEGATIVE",
                            "phrase": phrase[:80],
                        })
                        break
        return results
    
    # --- Topic modeling (LDA) ----
    @staticmethod
    def _extract_topics(texts: list[str]) -> list:
        """
        Lightweight LDA over the provided texts (usually just one in real-time mode, more in batch mode).
        Returns top-2 topics with keyword lists and weights.
        """
        try:
            from sklearn.feature_extraction.text import CountVectorizer
            from sklearn.decomposition import LatentDirichletAllocation

            n_topics = min(3, len(texts))
            cv = CountVectorizer(max_features=50, stop_words="english", min_df=1)
            dtm = cv.fit_transform(texts)
            lda = LatentDirichletAllocation(n_components=n_topics, random_state=42, max_iter=5)
            lda.fit(dtm)
            terms = cv.get_feature_names_out()

            topics = []
            for i, comp in enumerate(lda.components_):
                top_indices = comp.argsort()[:-6:-1]
                top_kws = [terms[j] for j in top_indices]
                topics.append({
                    "topic": _TOPIC_LABELS.get(i, f"Topic {i+1}"),
                    "keywords": top_kws,
                    "weight": round(float(comp.max() / comp.sum()), 4) if comp.sum() > 0 else 0.0,
                })
            return topics[:2]
        except Exception as exc:
            logger.warning("LDA topic modeling failed: %s", exc)
            return []
        
    # --- Confidence scoring -----
    @staticmethod
    def _confidence_score(text: str, entities: list, dept: str) -> float:
        score = 0.5
        if entities: score += 0.15
        if dept != "Customer Support": score += 0.15
        if len(text) > 50: score += 0.10
        if len(text) > 100: score += 0.10
        return round(min(score, 0.99), 4)
    
    @staticmethod
    def _empty_result() -> dict:
        return {
            "root_cause": "Unknown", "product_mentioned": None,
            "department": "Customer Support", "severity": "MEDIUM",
            "intent": "general_feedback", "entities": [], "topics": [],
            "aspects": [], "confidence": 0.0,
        }
