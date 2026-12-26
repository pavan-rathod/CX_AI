"""
SentimentEngine - sentiment + emotion detection.

Default: a fast rule-based engine (lexicon + negation + intensifiers) that needs
no model downloads, so the whole platform works on a laptop.
Optional: set NLP_USE_TRANSFORMERS=true (and `pip install -r requirements-ml.txt`)
to use the RoBERTa sentiment and DistilRoBERTa emotion models instead.

Output keys match the nlp-service /analyze response and the SentimentResult model.
"""
import logging
import re

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Lexicons
# ---------------------------------------------------------------------------
_NEGATIVE = {
    "fail", "failed", "failing", "failure", "error", "errors", "bad", "wrong", "broken", "broke",
    "deducted", "cancel", "cancelled", "canceled", "refund", "angry", "worst", "terrible", "horrible",
    "awful", "disappointed", "disappointing", "disappointment", "fraud", "scam", "useless", "slow",
    "crash", "crashed", "crashes", "bug", "bugs", "lost", "missing", "delay", "delayed", "never", "poor",
    "waste", "pathetic", "disgusting", "unacceptable", "ridiculous", "unable", "cannot", "can't",
    "couldn't", "won't", "doesn't", "didn't", "nothing", "locked", "frustrated", "frustrating",
    "annoying", "rude", "stuck", "overcharged", "damaged", "faulty", "defective", "waiting", "waited",
    "issue", "issues", "problem", "problems", "complaint", "fix", "hate", "unhappy", "unresponsive",
}
_WEAK_NEGATIVE = {"issue": 0.5, "issues": 0.5, "problem": 0.5, "problems": 0.5, "fix": 0.5, "complaint": 0.7}

_POSITIVE = {
    "great", "excellent", "amazing", "love", "loved", "happy", "fast", "good", "perfect", "awesome",
    "wonderful", "fantastic", "best", "helpful", "easy", "smooth", "satisfied", "resolved", "quick",
    "quickly", "recommend", "recommended", "beautiful", "outstanding", "intuitive", "improved", "thank",
    "thanks", "pleased", "impressed", "patient", "friendly", "saves", "superb", "brilliant", "delighted",
    "reliable", "seamless", "nice", "useful", "enjoy", "enjoyed",
}

_NEGATORS = {
    "not", "no", "never", "cannot", "can't", "couldn't", "won't", "wouldn't", "isn't", "wasn't",
    "doesn't", "didn't", "don't", "hardly",
}
_INTENSIFIERS = {"very", "extremely", "really", "so", "absolutely", "totally", "completely", "highly", "super", "too"}

_NEGATIVE_PHRASES = [
    "not working", "no response", "no reply", "never arrived", "never received", "did not work",
    "doesn't work", "does nothing", "not resolved", "not received", "not been processed", "nobody responded",
    "no one responded", "timing out", "timed out", "still waiting", "money was deducted",
]

_POSITIVE_PHRASES = [
    "works well", "working well", "works great", "no issues", "no problems", "went well", "well done", "thank you",
]

_EMOTIONS = {
    "anger": {"angry", "furious", "outrageous", "unacceptable", "scam", "fraud", "rude", "worst", "pathetic",
              "disgusting", "ridiculous", "hate", "terrible", "horrible"},
    "frustration": {"frustrated", "frustrating", "annoying", "again", "still", "waiting", "waited", "stuck",
                    "unable", "cannot", "can't", "fail", "failed", "failure", "crash", "crashed", "slow",
                    "locked", "never", "nothing", "lost", "broken", "wrong", "broke", "deducted"},
    "disappointment": {"disappointed", "disappointing", "disappointment", "poor", "unhappy", "sad", "expected"},
    "urgency": {"urgent", "urgently", "asap", "immediately", "emergency", "critical"},
    "happiness": {"happy", "love", "loved", "delighted", "wonderful", "fantastic", "amazing", "awesome", "great",
                  "pleased", "thank", "thanks", "enjoy", "enjoyed"},
    "excitement": {"excited", "exciting", "wow", "incredible", "brilliant", "superb", "outstanding"},
    "satisfaction": {"satisfied", "helpful", "resolved", "recommend", "recommended", "excellent", "good", "perfect",
                     "smooth", "easy", "intuitive", "improved", "patient", "friendly", "reliable", "seamless",
                     "best", "useful", "saves", "fast", "quick", "quickly"},
}
_NEG_EMOTIONS = ("anger", "frustration", "disappointment", "urgency")
_POS_EMOTIONS = ("happiness", "excitement", "satisfaction")

_HF_EMOTION_MAP = {
    "joy": "happiness", "anger": "anger", "sadness": "disappointment", "fear": "urgency",
    "surprise": "excitement", "disgust": "anger", "neutral": "neutral",
}

# ---------------------------------------------------------------------------
# Cross-industry vocabulary (telecom, banking, retail, healthcare, travel, SaaS, utilities)
# ---------------------------------------------------------------------------
_NEGATIVE.update({
    "outage", "outages", "dropped", "dropping", "drops", "disconnect", "disconnected", "disconnecting",
    "unreachable", "unstable", "laggy", "lag", "lagging", "buffering", "expensive", "overpriced", "hidden",
    "spam", "harassment", "harassing", "ignored", "unprofessional", "incompetent", "misleading", "cheated",
    "cheat", "refused", "denied", "unresolved", "pending", "delays", "late", "worse", "unreliable", "defect",
    "dirty", "noisy", "overcrowded", "expired", "declined", "blocked", "suspended", "deactivated",
    "unauthorized", "fraudulent", "inaccurate", "confusing", "complicated", "cumbersome", "tedious", "glitch",
    "glitches", "freezes", "freezing", "hangs", "unavailable", "unfair", "untrained", "careless", "negligent",
    "overbilled", "overcharge", "overcharges", "penalty", "penalties", "abusive", "shameful", "disgusted",
    "regret", "leaking", "stale", "substandard", "inferior", "wasted", "hassles", "nightmare", "joke", "mess",
    "chaos", "congested", "congestion", "overloaded", "rejected", "lagged", "stuttering", "choppy", "garbled",
})
_WEAK_NEGATIVE.update({"pending": 0.5, "late": 0.8, "hidden": 0.7, "lag": 0.8, "congested": 0.8})
_POSITIVE.update({
    "smooth", "stable", "affordable", "clean", "comfortable", "prompt", "promptly", "efficient", "efficiently",
    "courteous", "professional", "responsive", "flawless", "convenient", "generous", "supportive", "caring",
    "knowledgeable", "swiftly", "timely", "dependable", "polite", "spotless", "cozy", "tasty", "delicious",
})
_NEGATIVE_PHRASES.extend([
    "no signal", "no network", "no coverage", "no internet", "no service", "call drop", "call drops", "dropped calls",
    "keeps disconnecting", "keeps dropping", "poor network", "network issue", "network problem", "not satisfied",
    "not happy", "too expensive", "hidden charges", "hidden fees", "extra charges", "double charged", "charged twice",
    "waste of money", "not responding", "no one responds", "nobody called", "never called back", "long wait",
    "not delivered", "never delivered", "wrong amount", "incorrect bill", "wrong bill", "bill shock", "not refunded",
    "is down", "was down", "went down", "network down", "server down", "out of stock", "slow internet",
])
_NEGATIVE.update({"crawling", "crawl", "forever"})
_NEGATIVE_PHRASES.extend([
    "cut off", "barely get", "nobody solved", "no one solved", "no one called back", "nobody called back", "nobody helped",
    "no one helped", "not solved", "not applied", "not fixed", "did not come", "did not help", "did not solve", "did not arrive",
    "did not respond", "didn't help", "didn't solve", "didn't come", "taking forever", "takes forever", "no information",
    "no update", "no updates", "without fixing", "closes my ticket", "closed my ticket", "kept me on hold", "on hold for",
    "has been down", "been down", "not informed", "nobody informed", "nobody explained", "no one explained",
])
_POSITIVE_PHRASES.extend([
    "highly recommend", "very satisfied", "works perfectly", "great value", "good value", "value for money",
    "hassle free", "resolved quickly", "excellent service", "thank you so much", "always helpful",
])
_EMOTIONS["frustration"].update({"disconnected", "dropped", "outage", "delays", "unresolved", "pending", "ignored", "congested", "lag", "buffering"})
_EMOTIONS["anger"].update({"cheated", "misleading", "harassment", "abusive", "shameful", "unprofessional", "fraudulent", "unfair"})
_EMOTIONS["disappointment"].update({"inferior", "substandard", "regret", "overpriced", "expensive"})

_TOKEN_RE = re.compile(r"[a-z]+(?:'[a-z]+)?")


class SentimentEngine:
    """Rule-based by default, transformer-based when enabled and installed."""

    def __init__(self, use_transformers: bool = False,
                 sentiment_model: str = "cardiffnlp/twitter-roberta-base-sentiment-latest",
                 emotion_model: str = "j-hartmann/emotion-english-distilroberta-base"):
        self._hf_sentiment = None
        self._hf_emotion = None
        if use_transformers:
            try:
                from transformers import pipeline  # optional heavy dependency
                self._hf_sentiment = pipeline("sentiment-analysis", model=sentiment_model)
                self._hf_emotion = pipeline("text-classification", model=emotion_model, top_k=None)
                logger.info("SentimentEngine: transformer models loaded")
            except Exception as exc:
                logger.warning("SentimentEngine: transformers unavailable, using rule-based engine (%s)", exc)
                self._hf_sentiment = self._hf_emotion = None

    # ------------------------------------------------------------------ public
    def analyze(self, text: str) -> dict:
        text = (text or "").strip()
        if not text:
            return self._result("NEUTRAL", 0.5, "neutral", 0.5, {"neutral": 1.0}, stub=True, model="empty")
        if self._hf_sentiment is not None:
            try:
                return self._analyze_transformer(text)
            except Exception as exc:
                logger.error("Transformer analysis failed, falling back to rules: %s", exc)
        return self._analyze_rules(text)

    # ------------------------------------------------------------- rule-based
    def _analyze_rules(self, text: str) -> dict:
        lowered = text.lower().replace("’", "'")
        tokens = _TOKEN_RE.findall(lowered)
        pos = neg = 0.0

        for i, tok in enumerate(tokens):
            weight = 1.5 if i > 0 and tokens[i - 1] in _INTENSIFIERS else 1.0
            negated = any(t in _NEGATORS for t in tokens[max(0, i - 3):i])
            if tok in _POSITIVE:
                if negated:
                    neg += 0.8 * weight          # "not good"
                else:
                    pos += weight
            elif tok in _NEGATIVE:
                if negated and tok not in _NEGATORS:
                    pos += 0.6 * weight          # "no issues", "not slow"
                else:
                    neg += _WEAK_NEGATIVE.get(tok, 1.0) * weight

        for phrase in _NEGATIVE_PHRASES:
            if phrase in lowered:
                neg += 2.0
        for phrase in _POSITIVE_PHRASES:
            if phrase in lowered:
                pos += 1.0

        shouting = sum(1 for w in re.findall(r"\b[A-Z]{3,}\b", text))
        if shouting >= 2 and neg >= pos:
            neg += 1.0

        net = pos - neg
        if net <= -1.0:
            label, confidence = "NEGATIVE", min(0.97, 0.62 + 0.09 * abs(net))
        elif net >= 1.0:
            label, confidence = "POSITIVE", min(0.97, 0.62 + 0.09 * abs(net))
        else:
            label, confidence = "NEUTRAL", 0.6

        emotion, emotion_score, all_emotions = self._emotion_from_rules(tokens, label)
        scores = {"POSITIVE": pos + 0.1, "NEGATIVE": neg + 0.1, "NEUTRAL": 1.0 if abs(net) < 1 else 0.3}
        total = sum(scores.values())
        result = self._result(label, round(confidence, 4), emotion, emotion_score, all_emotions,
                              stub=True, model="rule-based-v1")
        result["all_scores"] = {k: round(v / total, 4) for k, v in scores.items()}
        return result

    @staticmethod
    def _emotion_from_rules(tokens, label):
        token_set = list(tokens)
        counts = {name: sum(1 for t in token_set if t in words) for name, words in _EMOTIONS.items()}
        if label == "NEGATIVE":
            candidates, default = _NEG_EMOTIONS, "frustration"
        elif label == "POSITIVE":
            candidates, default = _POS_EMOTIONS, "satisfaction"
        else:
            candidates, default = tuple(_EMOTIONS), "neutral"

        hits = {name: counts[name] for name in candidates if counts[name] > 0}
        if not hits:
            return default, 0.6 if default != "neutral" else 0.5, {default: 1.0}
        top = max(candidates, key=lambda n: counts[n])   # ties resolved by candidate order
        total = sum(hits.values())
        all_emotions = {name: round(c / total, 4) for name, c in hits.items()}
        return top, round(min(0.95, 0.55 + 0.12 * counts[top]), 4), all_emotions

    # ------------------------------------------------------------ transformers
    def _analyze_transformer(self, text: str) -> dict:
        snippet = text[:512]
        sent = self._hf_sentiment(snippet)[0]
        label = str(sent["label"]).upper()
        label = {"LABEL_0": "NEGATIVE", "LABEL_1": "NEUTRAL", "LABEL_2": "POSITIVE"}.get(label, label)
        emotion, emotion_score, all_emotions = "neutral", 0.5, {"neutral": 1.0}
        if self._hf_emotion is not None:
            emotions = self._hf_emotion(snippet)
            if emotions and isinstance(emotions[0], list):
                emotions = emotions[0]
            mapped = {}
            for item in emotions:
                name = _HF_EMOTION_MAP.get(str(item["label"]).lower(), str(item["label"]).lower())
                mapped[name] = max(mapped.get(name, 0.0), round(float(item["score"]), 4))
            emotion = max(mapped, key=mapped.get)
            emotion_score, all_emotions = mapped[emotion], mapped
        return self._result(label, round(float(sent["score"]), 4), emotion, emotion_score, all_emotions,
                            stub=False, model="roberta-sentiment-v1")

    # ------------------------------------------------------------------ helper
    @staticmethod
    def _result(label, score, emotion, emotion_score, all_emotions, stub, model):
        return {
            "sentiment_label": label,
            "sentiment_score": score,
            "confidence": score,
            "emotion": emotion,
            "emotion_score": emotion_score,
            "all_emotions": all_emotions,
            "model_used": model,
            "stub": stub,
        }


_engine = None


def get_engine(use_transformers: bool = False, **kwargs) -> SentimentEngine:
    """Process-wide singleton (loading transformer models per request would be very slow)."""
    global _engine
    if _engine is None:
        _engine = SentimentEngine(use_transformers=use_transformers, **kwargs)
    return _engine
