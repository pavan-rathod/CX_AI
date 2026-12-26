from datetime import datetime
from app import db 
from app.models.types import GUID 
from app.models.mixins import BaseModel

class Prediction(db.Model, BaseModel):
    """No TimestampMixin - predicted_at IS the timestamp of record."""
    __tablename__ = "predictions"

    tenant_id = db.Column(GUID(), db.ForeignKey("tenants.id"), nullable=True, index=True)
    user_id = db.Column(GUID(), db.ForeignKey("users.id"), nullable=True, index=True)
    ticket_id = db.Column(GUID(), db.ForeignKey("tickets.id"), nullable=True, index=True)

    prediction_type = db.Column(db.String(50), nullable=False, index=True)  #churn/escalation/csat/resolution_time
    score = db.Column(db.Float, nullable=False)
    risk_level = db.Column(db.String(20), nullable=True)    #LOW/MEDIUM/HIGH

    features_used = db.Column(db.JSON, nullable=True)
    top_reasons = db.Column(db.JSON, nullable=True)     # SHAP/LIME explanation output
    model_version = db.Column(db.String(100), nullable=True)

    predicted_at = db.Column(db.DateTime, default=datetime.utcnow,
                             nullable=False, index=True)
    
    user = db.relationship("User")
    ticket = db.relationship("Ticket")

    __table_args__ = (
        db.Index("ix_prediction_user_type", "user_id", "prediction_type"),
    )

    def to_dict(self) -> dict:
        return {
            "id": str(self.id),
            "tenant_id": str(self.tenant_id) if self.tenant_id else None,
            "user_id": str(self.user_id) if self.user_id else None,
            "ticket_id": str(self.ticket_id) if self.ticket_id else None,
            "prediction_type": self.prediction_type,
            "score": self.score,
            "risk_level": self.risk_level,
            "top_reasons": self.top_reasons,
            "model_version": self.model_version,
            "predicted_at": self.predicted_at.isoformat(),
        }
    
    def __repr__(self):
        return f"<Prediction {self.prediction_type} = {self.score} [{self.risk_level}]>"
    
    