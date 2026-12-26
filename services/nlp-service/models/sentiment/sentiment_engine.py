# ------------------------------
# SENTIMATE ENGINE 
# ------------------------------

"""
Module 2 - Sentiment Intelligence Engine.

Uses a fine-tuned RoBERTa model (cardiffnlp/twitter-roberta-base-sentiment-latest)
as the primary classifier. Falls back to a VADER-style keyword heuristic when the 
transformer model is unavailable (CI environments, low-memory machines).

Output schema:
    {
        "sentiment_label": "POSITIVE" | "NEGATIVE" | "NEUTRAL",
        "sentiment_score": 0.0-1.0,     <- confidence of the predicted label
        "confidence": 0.0-1.0,
        "all_scores": { "POSITIVE": float, "NEGATIVE": float, "NEUTRAL": float },
        "model_used": str,
        "stub": bool,       <- True when heuristic fallback was used
    }
"""
import logging
from utils.model_loader import registry
from utils.text_cleaner import truncate

logger = logging.getLogger(__name__)

# Label normalisation map (model outputs vary)
_LABEL_MAP = {
    "LABEL_0": "NEGATIVE", "LABEL_1": "NEUTRAL", "LABEL_2": "POSITIVE",
    "negative": "NEGATIVE", "neutral": "NEUTRAL", "positive": "POSITIVE",
    "NEGATIVE": "NEGATIVE", "NEUTRAL": "NEUTRAL", "POSITIVE": "POSITIVE",
}

# Simple negative / positive keyword sets for stub mode 
_NEGATIVE_KW = {
    "fail","error","bad","wrong","broken","deducted","cancel","refund",
    "angry","worst","terrible","horrible","awful","disappointed","fraud",
    "scam","useless","slow","crash","bug","lost","missing","delay","never",
    "poor","waste","pathetic","disgusting","unacceptable","ridiculous",
}
_POSITIVE_KW = {
    "great","excellent","amazing","love","happy","fast","good","perfect",
    "awesome","wonderful","fantastic","best","helpful","easy","smooth",
    "satisfied","resolved","quick","recommended","beautiful","outstanding",
}

class SentimentEngine:
    """
    Wraps the transformer sentiment pipeline loaded by ModelLoader.
    Instantiate once and reuse - model is held in the registry singleton.
    """

    def __init__(self, model_name: str = "cardiffnlp/twitter-roberta-base-sentiment-latest"):
        self.model_name = model_name
        self._model = None 
        self._load()

    def _load(self):
        self._model = registry.get("sentiment")
        if self._model:
            logger.debug("SentimentEngine: using pre-loaded model")
        else:
            logger.warning("SentimentEngine: transformer model not in registry - stub mode active")

    # --------- Public API ---------
    def analyze(self, text: str) -> dict:
        """Run sentiment analysis on raw text. Returns enriched result dict."""
        if not text or not isinstance(text, str):
            return self._empty_result()
        
        text = truncate(text.strip(), 512)

        if self._model is None:
            self._load()       # retry in case it loaded after init 

        if self._model:
            return self._transformer_analyze(text)
        return self._stub_analyze(text)
    
    def batch_analyze(self, texts: list[str]) -> list[dict]:
        """Analyze a list of texts - more efficient than calling analyze() in a loop"""
        if not texts:
            return []
        if self._model is None:
            self._load()
        if self._model:
            return self._transformer_batch(texts)
        return [self._stub_analyze(t) for t in texts]
    
    # ----- Transformer path ------
    def _transformer_analyze(self, text:str) -> dict:
        try:
            result = self._model(text)[0]
            label = _LABEL_MAP.get(result["label"], "NEUTRAL")
            score = round(float(result["score"]), 4)

            # Build all_scores from a single-output model 
            # (some HF models return only the top label)
            all_scores = {
                "POSITIVE": 0.0, "NEGATIVE": 0.0, "NEUTRAL": 0.0,
                label: score,
            }
            return {
                "sentiment_label": label,
                "sentiment_score": score,
                "confidence": score,
                "all_scores": all_scores,
                "model_used": self.model_name,
                "stub": False,
            }
        except Exception as exc:
            logger.error("Transformer sentiment failed: %s", exc)
            return self._stub_analyze(text)
        
    def _transformer_batch(self, texts: list[str]) -> list[dict]:
        try:
            cleaned = [truncate(t.strip(), 512) for t in texts]
            results = self._model(cleaned)
            return [
                {
                    "sentiment_label": _LABEL_MAP.get(r["label"], "NEUTRAL"),
                    "sentiment_score": round(float(r["score"]), 4),
                    "confidence": round(float(r["score"]), 4),
                    "all_scores": {"POSITIVE":0.0, "NEGATIVE":0.0, "NEUTRAL":0.0, _LABEL_MAP.get(r["label"],"NEUTRAL") : round(float(r["score"]),4)},
                    "model_used": self.model_name,  
                    "stub": False,              
                }
                for r in results
            ]
        except Exception as exc:
            logger.error("Batch sentiment failed: %s", exc)
            return [self._stub_analyze(t) for t in texts]
        
    # ----- Stub / heuristic path ------
    @staticmethod
    def _stub_analyze(text: str) -> dict:
        """
        Fast keyword-based heuristic for environments where the transformer
        model is not loaded. Accuracy is lower but the API contract is identical.
        """
        words = set(text.lower().split())
        neg_hit = len(words & _NEGATIVE_KW)
        pos_hit = len(words & _POSITIVE_KW)

        if neg_hit > pos_hit:
            label, score = "NEGATIVE", min(0.65 + neg_hit * 0.04, 0.95)
        elif pos_hit > neg_hit:
            label, score = "POSITIVE", min(0.65 + pos_hit * 0.04, 0.95)
        else:
            label, score = "NEUTRAL", 0.60
        
        return {
            "sentiment_label": label,
            "sentiment_score": round(score, 4),
            "confidence": round(score, 4),
            "all_scores": {
                "POSITIVE": round(score if label == "POSITIVE" else 0.1, 4),
                "NEGATIVE": round(score if label == "NEGATIVE" else 0.1, 4),
                "NEUTRAL": round(score if label == "NEUTRAL" else 0.1, 4),
            },
            "model_used": "keyword-heuristic",
            "stub": True,
        }
    
    @staticmethod
    def _empty_result() -> dict:
        return {
            "sentiment_label": "NEUTRAL",
            "sentiment_score": 0.5,
            "confidence": 0.5,
            "all_score": {"POSITIVE":0.0,"NEGATIVE":0.0,"NEUTRAL":1.0},
            "model_used": "none",
            "stub": True,
        }


