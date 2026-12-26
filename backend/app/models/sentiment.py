from app import db 
from app.models.types import GUID 
from app.models.mixins import BaseModel, TimestampMixin

class SentimentResult(db.Model, BaseModel, TimestampMixin):
    __tablename__ = "sentiment_results"

    feedback_id = db.Column(GUID(), db.ForeignKey("feedback.id"),
                            nullable=False, unique=True, index=True)
    
    sentiment_label = db.Column(db.String(20), nullable=False)      # POSITIVE / NEGATIVE / NEUTRAL
    sentiment_score = db.Column(db.Float, nullable=False)

    emotion = db.Column(db.String(50), nullable=True)       # anger / frustration / ...
    emotion_score = db.Column(db.Float, nullable=True) 
    all_emotions = db.Column(db.JSON, nullable=True)        # full breakdown {emotion: score}

    confidence = db.Column(db.Float, nullable=True)
    model_version = db.Column(db.String(100), nullable=True, default="roberta-sentiment-v1")

    feedback = db.relationship("Feedback", back_populates="sentiment_result")

    def to_dict(self) -> dict:
        return {
            "id": str(self.id),
            "feedback_id": str(self.feedback_id),
            "sentiment_label": self.sentiment_label,
            "sentiment_score": self.sentiment_score,
            "emotion": self.emotion,
            "emotion_score": self.emotion_score,
            "all_emotions": self.all_emotions,
            "confidence": self.confidence,
            "model_version": self.model_version,
            "created_at": self.created_at.isoformat(),
        }
    
    def __repr__(self):
        return f"<SentimentResult {self.sentiment_label} ({self.sentiment_score})>"