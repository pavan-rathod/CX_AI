from app import db 
from app.models.types import GUID
from app.models.mixins import BaseModel, TimestampMixin 
from app.models.enums import FeedbackStatus

class Feedback(db.Model, BaseModel, TimestampMixin):
    __tablename__ = "feedback"

    tenant_id = db.Column(GUID(), db.ForeignKey("tenants.id"), nullable=True, index=True)
    user_id = db.Column(GUID(), db.ForeignKey("users.id"), nullable=True, index=True)

    # Reference to the full raw document in MongoDB (Module 1 ingestion pipeline)
    mongo_id = db.Column(db.String(64), nullable=True, index=True)

    source = db.Column(db.String(50), nullable=False, default="api") # api/csv/email/chat/social_media/call_transcript/crm
    channel = db.Column(db.String(100), nullable=True)

    raw_text = db.Column(db.Text, nullable=False)
    cleaned_text = db.Column(db.Text, nullable=True)
    language = db.Column(db.String(10), nullable=True, default="en")

    # Denormalised copies for fast dashboard filterning/sorting - 
    # kept in sync with SentimentResult by the NLP worker (Module 2).
    sentiment_label = db.Column(db.String(20), nullable=True, index=True)
    sentiment_score = db.Column(db.Float, nullable=True)
    emotion = db.Column(db.String(50), nullable=True)

    status = db.Column(db.String(50), nullable=False,
                       default=FeedbackStatus.PENDING.value, index=True)
    
    tenant = db.relationship("Tenant", back_populates="feedback_entries")
    user = db.relationship("User", back_populates="feedback_entries",
                           foreign_keys=[user_id])
    
    sentiment_result = db.relationship("SentimentResult", back_populates="feedback",
                                       uselist=False, cascade="all, delete-orphan")
    root_cause_result = db.relationship("RootCauseResult", back_populates="feedback",
                                        uselist=False, cascade="all, delete-orphan")
    ticket = db.relationship("Ticket", back_populates="feedback",
                             uselist=False, cascade="all, delete-orphan")
    __table_args__ = (
        db.Index("ix_feedback_tenant_created", "tenant_id", "created_at"),
    )

    def to_dict(self, include_results: bool = False) -> dict:
        data = {
            "id": str(self.id),
            "tenant_id": str(self.tenant_id) if self.tenant_id else None,
            "user_id": str(self.user_id) if self.user_id else None,
            "source": self.source,
            "channel": self.channel,
            "raw_text": self.raw_text,
            "language": self.language,
            "sentiment_label": self.sentiment_label,
            "sentiment_score": self.sentiment_score,
            "emotion": self.emotion,
            "status": self.status,
            "created_at": self.created_at.isoformat(),
        }
        if include_results:
            data["sentiment_result"] = self.sentiment_result.to_dict() if self.sentiment_result else None 
            data["root_cause_result"] = self.root_cause_result.to_dict() if self.root_cause_result else None 
            data["ticket"] = self.ticket.to_dict() if self.ticket else None 
        return data 
    
    def __repr__(self):
        return f"<Feedback {self.id} [{self.status}]>"
