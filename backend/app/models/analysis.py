"""Insights Studio: one AnalysisRun per uploaded file, one AnalysisItem per analysed comment."""
from app import db
from app.models.mixins import BaseModel, TimestampMixin
from app.models.types import GUID


class AnalysisRun(db.Model, BaseModel, TimestampMixin):
    __tablename__ = "analysis_runs"

    tenant_id = db.Column(GUID(), db.ForeignKey("tenants.id"), nullable=True, index=True)
    created_by = db.Column(GUID(), db.ForeignKey("users.id"), nullable=True)
    name = db.Column(db.String(200), nullable=False)
    filename = db.Column(db.String(255))
    file_format = db.Column(db.String(10))
    industry = db.Column(db.String(30))
    status = db.Column(db.String(20), default="completed")
    row_count = db.Column(db.Integer, default=0)
    skipped_count = db.Column(db.Integer, default=0)
    config = db.Column(db.JSON)    # which columns were used
    summary = db.Column(db.JSON)   # the whole executive dashboard payload

    def to_dict(self, include_summary=False):
        s = self.summary or {}
        kpis, meta = s.get("kpis") or {}, s.get("meta") or {}
        issues = s.get("issues") or []
        data = {
            "id": str(self.id), "name": self.name, "filename": self.filename, "file_format": self.file_format,
            "industry": self.industry, "industry_label": (meta.get("industry") or {}).get("label"),
            "status": self.status, "row_count": self.row_count, "skipped_count": self.skipped_count,
            "date_from": meta.get("date_from"), "date_to": meta.get("date_to"),
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "created_by": str(self.created_by) if self.created_by else None,
            "headline": {
                "total": kpis.get("total"), "negative_pct": kpis.get("negative_pct"), "positive_pct": kpis.get("positive_pct"),
                "nss": kpis.get("nss"), "churn_intent_count": kpis.get("churn_intent_count"),
                "top_issue": issues[0]["label"] if issues else None,
            },
        }
        if include_summary:
            data["summary"] = s
            data["config"] = self.config
        return data


class AnalysisItem(db.Model, BaseModel):
    __tablename__ = "analysis_items"

    run_id = db.Column(GUID(), db.ForeignKey("analysis_runs.id"), nullable=False, index=True)
    row_index = db.Column(db.Integer)
    text = db.Column(db.Text, nullable=False)
    sentiment_label = db.Column(db.String(10), index=True)
    polarity = db.Column(db.Float)
    emotion = db.Column(db.String(30))
    issue_key = db.Column(db.String(60), index=True)
    issue_label = db.Column(db.String(120))
    severity = db.Column(db.String(10))
    churn_intent = db.Column(db.Boolean, default=False, index=True)
    churn_signal = db.Column(db.String(80))
    priority = db.Column(db.Float)
    event_date = db.Column(db.Date)
    rating = db.Column(db.Float)
    customer_ref = db.Column(db.String(120))
    dims = db.Column(db.JSON)
    keywords = db.Column(db.JSON)

    def to_dict(self):
        return {
            "id": str(self.id), "row_index": self.row_index, "text": self.text, "sentiment_label": self.sentiment_label,
            "polarity": self.polarity, "emotion": self.emotion, "issue_key": self.issue_key, "issue_label": self.issue_label,
            "severity": self.severity, "churn_intent": bool(self.churn_intent), "churn_signal": self.churn_signal,
            "priority": self.priority, "event_date": self.event_date.isoformat() if self.event_date else None,
            "rating": self.rating, "customer_ref": self.customer_ref, "dims": self.dims or {}, "keywords": self.keywords or [],
        }
