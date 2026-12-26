from datetime import datetime
from app import db 
from app.models.types import GUID
from app.models.mixins import BaseModel, TimestampMixin
from app.models.enums import TicketStatus

class Ticket(db.Model, BaseModel, TimestampMixin):
    __tablename__ = "tickets"

    tenant_id = db.Column(GUID(), db.ForeignKey("tenants.id"), nullable=True, index=True)
    feedback_id = db.Column(GUID(), db.ForeignKey("feedback.id"), nullable=True, unique=True, index=True)

    created_by = db.Column(GUID(), db.ForeignKey("users.id"), nullable=True)
    assigned_to = db.Column(GUID(), db.ForeignKey("users.id"), nullable=True, index=True)

    subject = db.Column(db.String(255), nullable=True)
    description = db.Column(db.Text, nullable=True)

    root_cause = db.Column(db.String(255), nullable=True)
    department = db.Column(db.String(100), nullable=True)
    severity = db.Column(db.String(20), nullable=True, default="MEDIUM")

    status = db.Column(db.String(50), nullable=False,
                       default=TicketStatus.OPEN.value, index=True)
    
    resolution = db.Column(db.Text, nullable=True)
    resolution_steps = db.Column(db.JSON, nullable=True)    #["step1", "step2", ...]
    estimated_resolution_at = db.Column(db.DateTime, nullable=True)
    resolved_at = db.Column(db.DateTime, nullable=True)

    feedback = db.relationship("Feedback", back_populates="ticket")
    agent = db.relationship("User", back_populates="assigned_tickets", foreign_keys=[assigned_to])
    customer = db.relationship("User", foreign_keys=[created_by])
    comments = db.relationship("TicketComment", back_populates="ticket", 
                               cascade="all, delete-orphan",
                               order_by="TicketComment.created_at")
    
    __table_args__ = (
        db.Index("ix_tickets_tenant_status", "tenant_id", "status"),
        db.Index("ix_tickets_agent_status", "assigned_to", "status"),
    )

    def mark_resolved(self):
        self.status = TicketStatus.RESOLVED.value
        self.resolved_at = datetime.utcnow()

    def to_dict(self, include_comments: bool = False) -> dict:
        data = {
            "id": str(self.id),
            "tenant_id": str(self.tenant_id) if self.tenant_id else None,
            "feedback_id": str(self.feedback_id) if self.feedback_id else None,
            "created_by": str(self.created_by) if self.created_by else None,
            "assigned_to": str(self.assigned_to) if self.assigned_to else None,
            "subject": self.subject,
            "description": self.description,
            "root_cause": self.root_cause,
            "department": self.department,
            "severity": self.severity,
            "status": self.status,
            "resolution": self.resolution,
            "resolution_steps": self.resolution_steps,
            "estimated_resolution_at": self.estimated_resolution_at.isoformat() if self.estimated_resolution_at else None,
            "resolved_at": self.resolved_at.isoformat() if self.resolved_at else None,
            "created_at": self.created_at.isoformat(),
        }
        if include_comments:
            data["comments"] = [c.to_dict() for c in self.comments]
        return data 
    
    def __repr__(self):
        return f"<Ticket {self.id} [{self.status}]>"
    
class TicketComment(db.Model, BaseModel, TimestampMixin):
    __tablename__ = "ticket_comments"

    ticket_id = db.Column(GUID(), db.ForeignKey("tickets.id"), nullable=False, index=True)
    author_id = db.Column(GUID(), db.ForeignKey("users.id"), nullable=True)

    comment = db.Column(db.Text, nullable=False)
    is_internal = db.Column(db.Boolean, default=False, nullable=False)      # agent-only note vs customer-visible

    ticket = db.relationship("Ticket", back_populates="comments")
    author = db.relationship("User")

    def to_dict(self) -> dict:
        return {
            "id": str(self.id),
            "ticket_id": str(self.ticket_id),
            "author_id": str(self.author_id) if self.author_id else None,
            "comment": self.comment,
            "is_internal": self.is_internal,
            "created_at": self.created_at.isoformat(),
        }
    
    def __repr__(self):
        return f"<TicketComment {self.id}>"
    
    