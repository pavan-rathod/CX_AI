"""Optional: let a local LLM (Ollama) polish the executive summary. Off by default (USE_OLLAMA=false)."""
import logging

logger = logging.getLogger(__name__)


def refine_summary(summary: dict, cfg) -> str:
    """Return a rewritten summary text, or '' when the LLM is disabled or unavailable. Numbers must stay unchanged."""
    if not cfg.get("USE_OLLAMA"):
        return ""
    try:
        import requests

        es = summary["executive_summary"]
        source = es["headline"] + "\n\n" + "\n\n".join(es["paragraphs"]) + "\n\nRecommended actions:\n- " + "\n- ".join(es["top_actions"])
        prompt = ("Rewrite this customer-feedback summary for a company executive in clear, direct language. "
                  "Keep every number, percentage and issue name exactly as written. Do not add facts.\n\n" + source)
        resp = requests.post(f"{cfg['OLLAMA_BASE_URL'].rstrip('/')}/api/generate",
                             json={"model": cfg["OLLAMA_MODEL"], "prompt": prompt, "stream": False,
                                   "options": {"temperature": 0.2, "num_predict": cfg.get("LLM_MAX_TOKENS", 1024)}},
                             timeout=cfg.get("OLLAMA_TIMEOUT", 120))
        resp.raise_for_status()
        return (resp.json().get("response") or "").strip()
    except Exception as exc:
        logger.warning("LLM summary refinement skipped: %s", exc)
        return ""
