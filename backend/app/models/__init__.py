"""
CX AI - SQLAlchemy models package.

Every model is imported here so Flask-Migrate / db.create_all() can see them.
Import order follows the foreign-key dependencies.
"""
from app.models.tenant import Tenant
from app.models.user import User
from app.models.feedback import Feedback
from app.models.ticket import Ticket, TicketComment
from app.models.sentiment import SentimentResult
from app.models.root_cause import RootCauseResult
from app.models.prediction import Prediction
from app.models.knowledge_base import KnowledgeBaseDoc
from app.models.report import Report
from app.models.analysis import AnalysisRun, AnalysisItem

__all__ = [
    "Tenant",
    "User",
    "Feedback",
    "Ticket",
    "TicketComment",
    "SentimentResult",
    "RootCauseResult",
    "Prediction",
    "KnowledgeBaseDoc",
    "Report",
    "AnalysisRun",
    "AnalysisItem",
]
