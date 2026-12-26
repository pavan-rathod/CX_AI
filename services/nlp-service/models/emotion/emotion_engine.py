# -------------------------------
# EMOTION ENGINE
# -------------------------------

"""
Module 2 - Emotion Detection Engine.

Detects 7 emotion types from text using a DistilRoBERTa model
(j-hartmann/emotion-english-distilroberta-base).

Emotion classes: anger | disgust | fear | joy | neutral | sadness | surprise 
-> Mapped to CX AI business labels: anger | frustration | happiness | excitement | satisfaction | disappointment | urgency

Output schema:
    {
        "emotion": str,     <- top emotion (CX AI label)
        "emotion_score": float,     <- confidence of top emotion
        "all_emotions": { label: score, ...},
        "model_used": str,
        "stub": bool,
    }
"""
import logging
from utils.model_loader import registry
from utils.text_cleaner import truncate

logger = logging.getLogger(__name__)

# Map HuggingFace labels -> CX AI business emotion labels 
_EMOTION_MAP = {
    "anger": "anger",
    "disgust": "frustration",
    "fear": "frustration",
    "joy": "happiness",
    "neutral": "satisfaction",
    "sadness": "disappointment",
    "surprise": "excitement",
    # Direct pass-through if already mapped
    "frustration": "frustration",
    "happiness": "happiness",
    "excitement": "excitement",
    "satisfaction": "satisfaction",
    "disappointment": "disappointment",
    "urgency": "urgency",
}

# Keyword -> emotion mapping for stub mode 
_URGENCY_KW = {"urgent", "immediately", "asap", "emergency", "critical", "now", "help"}
_ANGER_KW = {"angry", "furious", "unacceptable", "disgraceful", "outrageous", "hate"}
_FRUSTRATION_KW = {"frustrated", "disappointed", "failed", "error", "broken", "useless", "waste"}
_HAPPINESS_KW = {"happy", "love", "great", "excellent", "amazing", "wonderful", "fantastic"}
_EXCITEMENT_KW = {"excited", "wow", "incredible", "awesome", "outstanding"}

class EmotionEngine:
    """
    Wraps the HuggingFace emotion classification pipeline.
    Returns all emotion scores + the dominent emotion for each text.
    """

    def __init__(self, model_name: str = "j-hartmann/emotion-english-distilroberta-base"):
        self.model_name = model_name
        self._model = None 
        self._load()

    def _load(self):
        self._model = registry.get("emotion")
        if self._model:
            logger.debug("EmotionEngine: using pre-loaded model")
        else:
            logger.warning("EmotionEngine: model not in registry - stub mode active")

    # --- Public API --------------
    def analyze(self, text: str) -> dict:
        if not text:
            return self._empty_result()
        text = truncate(text.strip(), 512)
        if self._model is None:
            self._load()
        return self._transformer_analyze(text) if self._model else self._stub_analyze(text)
    
    def batch_analyze(self, texts: list[str]) -> list[dict]:
        if not texts:
            return []
        if self._model is None:
            self._load()
        if self._model:
            try:
                cleaned = [truncate(t.strip(), 512) for t in texts]
                results = self._model(cleaned)
                return [self._parse_result(r) for r in results]
            except Exception as exc:
                logger.error("Batch emotion failed: %s", exc)
        return [self._stub_analyze(t) for t in texts]
    
    # --- Transformer ------------
    def _transformer_analyze(self, text: str) -> dict:
        try:
            scores_raw = self._model(text[0])       # list of {label, score}
            return self._parse_result(scores_raw)
        except Exception as exc:
            logger.error("Transformer emotion failed: %s", exc)
            return self._stub_analyze(text)
        
    def _parse_result(self, scores_raw: list) -> dict:
        # scores_raw = [{"label": "anger", "score": 0.82}, ...]
        all_emotions = {}
        for item in scores_raw:
            cx_label = _EMOTION_MAP.get(item["label"].lower(), item["label"])
            # Keep highest score if multiple HF labels map to same CX label 
            prev = all_emotions.get(cx_label, 0.0)
            all_emotions[cx_label] = max(prev, round(float(item["score"]), 4))

        top_emotion = max(all_emotions, key=all_emotions.get)
        return {
            "emotion": top_emotion,
            "emotion_score": all_emotions[top_emotion],
            "all_emotions": all_emotions,
            "model_used": self.model_name,
            "stub": False,
        }
    
    # --- Stub -------------------
    @staticmethod
    def _stub_analyze(text: str) -> dict:
        words = set(text.lower().split())
        scores = {
            "urgency": min(len(words & _URGENCY_KW) * 0.25, 0.9),
            "anger": min(len(words & _ANGER_KW) * 0.25, 0.9),
            "frustration": min(len(words & _FRUSTRATION_KW) * 0.20, 0.9),
            "happiness": min(len(words & _HAPPINESS_KW) * 0.25, 0.9),
            "excitement": min(len(words & _EXCITEMENT_KW) * 0.25, 0.9),
            "disappointment": 0.0,
            "satisfaction": 0.0,
        }
        # Default to frustration if no keyword hit 
        if all(v == 0.0 for v in scores.values()):
            scores["satisfaction"] = 0.55

        top = max(scores, key=scores.get)
        # Ensure non-zero scores sum to something reasonable
        scores = {k: round(v if v > 0 else 0.05, 4) for k, v in scores.items()}

        return {
            "emotion": top,
            "emotion_score": round(scores[top], 4),
            "all_emotions": scores,
            "model_used": "keyword-heuristic",
            "stub": True,
        }
    
    @staticmethod
    def _empty_result() -> dict:
        return {
            "emotion": "satisfaction",
            "emotion_score": 0.5,
            "all_emotions": {"satisfaction": 0.5},
            "model_used": "none",
            "stub": True,
        }
