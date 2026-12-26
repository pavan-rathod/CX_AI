from app import db 
from app.models.types import GUID
from app.models.mixins import BaseModel, TimestampMixin

class Report(db.Model, BaseModel, TimestampMixin):
    __tablename__ = "reports"

    tenant_id = db.Column(GUID(), db.ForeignKey("tenants.id"), nullable=True, index=True)

    report_type = db.Column(db.String(50), nullable=False, index=True)      #weekly_leader/executive_summary/business_impact
    title = db.Column(db.String(255), nullable=False)
    generated_for_role = db.Column(db.String(50), nullable=True)    # leader/manager/executive

    period_start = db.Column(db.DateTime, nullable=True)
    period_end = db.Column(db.DateTime, nullable=True)

    content = db.Column(db.JSON, nullable=True)     # structured metrics/chart data 
    summary_text = db.Column(db.Text, nullable=True)    # LLM-generated narrative (Module 6/7)

    generated_by = db.Column(db.String(100), nullable=True, default="system")

    def to_dict(self) -> dict:
        return {
            "id": str(self.id),
            "tenant_id": str(self.tenant_id) if self.tenant_id else None,
            "report_type": self.report_type,
            "title": self.title,
            "generated_for_role": self.generated_for_role,
            "period_start": self.period_start.isoformat() if self.period_start else None,
            "period_end": self.period_end.isoformat() if self.period_end else None,
            "content": self.content,
            "summary_text": self.summary_text,
            "generated_by": self.generated_by,
            "created_at": self.created_at.isoformat(),
        }
    
    def __repr__(self):
        return f"<Report {self.report_type} ({self.title})>"