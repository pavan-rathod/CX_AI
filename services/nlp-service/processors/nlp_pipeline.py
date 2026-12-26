# ----------------------------------
# MODULE 2+3 PIPELINE ORCHESTRATION
# ----------------------------------

"""
NLP Pipeline Orchestrator.

Chains Modules 2 & 3 into a single call:
    1. Text preprocessing
    2. Sentiment analysis (Module 2 - SentimentEngine)
    3. Emotion detection (Module 2 - EmotionEngine)
    4. Root cause analysis (Module 3 - RootCauseEngine)

Returns a unified result dict ready to be:
    - Stored in PostgreSQL (via the Flask backend REST call)
    - Published to cx.feedback.processed Kafka topic
    - Pushed to connected React clients via WebSocket
"""

import logging
import time 
from typing import Optional

from models.sentiment.sentiment_engine import SentimentEngine
from models.emotion.emotion_engine import EmotionEngine
from models.root_cause.root_cause_engine import RootCauseEngine
from utils.text_cleaner import preprocess

logger = logging.getLogger(__name__)

class NLPPipeline:
    """
    Single-instance orchestrator - instantiate once at service startup so models are not reloaded per request.
    """
    def __init__(self):
        logger.info("Initialising NLP Pipeline...")
        self.sentiment_engine = SentimentEngine()
        self.emotion_engine = EmotionEngine()
        self.root_cause_engine = RootCauseEngine()
        logger.info("NLP Pipeline ready")

    # --- Single Item -------------
    def process(self, feedback_id: str, raw_text: str, tenant_id: Optional[str] = None, user_id: Optional[str] = None, source: str = "api") -> dict:
        """
        Full pipeline for a single feedback item.
        Returns the complete enriched result dict.
        """
        start = time.time()

        # 1. Preprocess
        prep = preprocess(raw_text)
        text = prep["cleaned"]

        if not text:
            logger.warning("Empty text after cleaning for feedback_id=%s", feedback_id)
            return self._empty_result(feedback_id)
            
        # 2. Sentiment
        sentiment = self.sentiment_engine.analyze(text)

        # 3. Emotion
        emotion = self.emotion_engine.analyze(text)

        # 4. Root Cause
        root_cause = self.root_cause_engine.analyze(text)

        elapsed = round(time.time() - start, 3)
        logger.info(
            "NLP processed feedback_id=%s | sentiment=%s | emotion=%s | dept=%s | %.3fs",
            feedback_id,
            sentiment.get("sentiment_label"),
            emotion.get("emotion"),
            root_cause.get("department"),
            elapsed,
        )

        return {
            # Identifiers
            "feedback_id": feedback_id,
            "tenant_id": tenant_id,
            "user_id": user_id,
            "source": source,

            # Preprocessed text
            "cleaned_text": text,
            "language": prep.get("language", "en"),
            "word_count": prep.get("word_count", 0),

            # Module 2 - Sentiment
            "sentiment_label": sentiment["sentiment_label"],
            "sentiment_score": sentiment["sentiment_score"],
            "confidence": sentiment["confidence"],
            "all_scores": sentiment.get("all_scores", {}),

            # Module 2 - Emotion
            "emotion": emotion["emotion"],
            "emotion_score": emotion["emotion_score"],
            "all_emotions": emotion.get("all_emotions", {}),

            # Module 3 - Root Cause
            "root_cause": root_cause["root_cause"],
            "product_mentioned": root_cause.get("product_mentioned"),
            "department": root_cause["department"],
            "severity": root_cause["severity"],
            "intent": root_cause["intent"],
            "entities": root_cause.get("entities", []),
            "topics": root_cause.get("topics", []),
            "aspects": root_cause.get("aspects", []),
            "rca_confidence": root_cause.get("confidence", 0.0),

            # Meta 
            "stub": sentiment.get("stub", False),
            "processing_item_s": elapsed,
            "status": "processed",
        }
    
    # --- Batch ------------------
    def process_batch(self, items: list[dict]) -> list[dict]:
        """
        Process a list of feedback items.
        Each item must have: feedback_id, text, tenant_id?, user_id?, source?
        """
        results = []
        for item in items:
            try:
                result = self.process(
                    feedback_id = item.get("feedback_id", ""),
                    raw_text = item.get("text", ""),
                    tenant_id = item.get("tenant_id"),
                    user_id = item.get("user_id"),
                    source = item.get("source", "api"),
                )
                results.append(result)
            except Exception as exc:
                logger.error("Pipeline failed for feedback_if=%s: %s", item.get("feedback_id"), exc)
                results.append({**self._empty_result(item.get("feedback_id","")), "error": str(exc)})
        return results 
    
    @staticmethod
    def _empty_result(feedback_id: str) -> dict:
        return {
            "feedback_id": feedback_id,
            "sentiment_label": "NEUTRAL",
            "sentiment_score": 0.5,
            "confidence": 0.5,
            "emotion": "satisfaction",
            "emotion_score": 0.5,
            "root_cause": "Unknown",
            "department": "Customer Support",
            "severity": "MEDIUM",
            "intent": "general_feedback",
            "entities": [],
            "topics": [],
            "aspects": [],
            "status": "failed",
            "stub": True,
        }
            
    