from app import db 
from app.models.types import GUID 
from app.models.mixins import BaseModel, TimestampMixin

class RootCauseResult(db.Model, BaseModel, TimestampMixin):
    __tablename__ = "root_cause_results"

    feedback_id = db.Column(GUID(), db.ForeignKey("feedback.id"),
                            nullable=False, unique=True, index=True)
    
    root_cause = db.Column(db.String(255), nullable=True)
    product_mentioned = db.Column(db.String(255), nullable=True)
    department = db.Column(db.String(100), nullable=True, index=True)
    severity = db.Column(db.String(20), nullable=True, default="MEDIUM", index=True)    #LOW/MEDIUM/HIGH/CRITICAL
    intent = db.Column(db.String(100), nullable=True)

    entities = db.Column(db.JSON, nullable=True)    #[["Visa card", "PRODUCT"], ...]
    topics = db.Column(db.JSON, nullable=True)      #[{"topic": "...", "weight":0.4}, ...]

    feedback = db.relationship("Feedback", back_populates="root_cause_result")

    def to_dict(self) -> dict:
        return {
            "id": str(self.id),
            "feedback_id": str(self.feedback_id),
            "root_cause": self.root_cause,
            "product_mentioned": self.product_mentioned,
            "department": self.department,
            "severity": self.severity,
            "intent": self.intent,
            "entities": self.entities,
            "topics": self.topics,
            "created_at": self.created_at.isoformat(),
        }
    
    def __repr__(self):
        return f"<RootCauseResult {self.root_cause} [{self.severity}]>"