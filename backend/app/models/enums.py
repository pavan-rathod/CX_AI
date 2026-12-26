"""String enums shared across models, routes, and services.
Stored as plain VARCHAR in the DB (via .value) for probability - these
classes exist for validation and to avoid magic strings scattered around.
"""

import enum

class UserRole(str, enum.Enum):
    CUSTOMER = "customer"
    AGENT = "agent"
    TEAM_LEADER = "team_leader"
    MANAGER = "manager"
    EXECUTIVE = "executive"
    ADMIN = "admin"

class FeedbackSource(str, enum.Enum):
    API = "api"
    CSV = "csv"
    EMAIL = "email"
    CHAT = "chat"
    SOCIAL_MEDIA = "social_media"
    CALL_TRANSCRIPT = "call_transcript"
    CRM = "crm"

class FeedbackStatus(str, enum.Enum):
    PENDING = "pending"
    PROCESSING = "processing"
    PROCESSED = "processed"
    FAILED = "failed"

class TicketStatus(str, enum.Enum):
    OPEN = "open"
    IN_PROGRESS = "in_progress"
    ESCALATED = "escalated"
    RESOLVED = "resolved"
    CLOSED = "closed"

class Severity(str, enum.Enum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"

class SentimentLabel(str, enum.Enum):
    POSITIVE = "POSITIVE"
    NEGATIVE = "NEGATIVE"
    NEUTRAL = "NEUTRAL"

class EmotionType(str, enum.Enum):
    ANGER = "anger"
    FRUSTRATION = "frustration"
    HAPPINESS = "happiness"
    EXCITEMENT = "excitement"
    SATISFACTION = "satisfaction"
    DISAPPOINTMENT = "disappointment"
    URGENCY = "urgency"

class PredictionType(str, enum.Enum):
    CHURN = "churn"
    ESCALATION = "escalation"
    CSAT = "csat"
    RESOLUTION_TIME = "resolution_time"

class RiskLevel(str, enum.Enum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"

class KBDocType(str, enum.Enum):
    FAQ = "faq"
    SOP = "sop"
    MANUAL = "manual"
    POLICY = "policy"
    TICKET = "ticket"

class ReportType(str, enum.Enum):
    WEEKLY_LEADER = "weekly_leader"
    EXECUTIVE_SUMMARY = "executive_summary"
    BUSINESS_IMPACT = "business_impact"