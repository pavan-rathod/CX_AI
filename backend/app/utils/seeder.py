"""
Demo data seeder.

Runs automatically on first boot in development (AUTO_SEED_DEMO) or via `flask init-local`.
Feedback is pushed through the SAME analysis pipeline as live traffic, so demo data is
consistent with what the dashboards compute. Seeded with a fixed RNG for repeatable demos.
"""
import hashlib
import logging
import random
import uuid
from datetime import datetime, timedelta

from app import db
from app.models.enums import UserRole
from app.models.feedback import Feedback
from app.models.knowledge_base import KnowledgeBaseDoc
from app.models.tenant import Tenant
from app.models.user import User

logger = logging.getLogger(__name__)

DEMO_PASSWORD = "Demo@1234"

SAMPLE_FEEDBACK = [
    "Payment failed three times but money was deducted from my account.",
    "The delivery was super fast! Love the new packaging.",
    "Unable to log in for two days. No response from support.",
    "Your customer care resolved my issue in under 10 minutes. Excellent!",
    "Refund has not been processed after 15 days. Very disappointed.",
    "App crashed during checkout. Lost my cart items.",
    "Great product quality. Will recommend to friends.",
    "I have been waiting for a callback for a week now.",
    "The new dashboard feature is intuitive and saves me a lot of time.",
    "Wrong item delivered twice. Please fix your logistics.",
    "Subscription auto-renewed without notification. Please refund.",
    "Support agent was very helpful and patient.",
    "Website is slow and keeps timing out during peak hours.",
    "Excellent onboarding experience. Loved the tutorial videos.",
    "My account was locked and the unlock email never arrived.",
    "Best service I have used in this category. Highly recommended.",
    "Product broke within a week of use. Poor quality control.",
    "Invoice has wrong billing address for three months now.",
    "The mobile app update improved performance significantly.",
    "Cannot download my invoices. The button does nothing.",
    "This is a fraud, my card was charged twice and nobody responded!",
    "Package arrived damaged and the courier was rude.",
    "How do I change my plan?",
    "I would like to update my delivery address.",
    "UPI transaction declined but the amount was debited. This is unacceptable.",
    "Checkout is smooth and the payment page loads quickly.",
]

KB_DOCS = [
    ("Payment failed but amount debited", "sop",
     "If a customer reports that a payment failed but the amount was debited, first locate the transaction reference in the "
     "payment gateway. When the gateway shows a debit without a successful order, raise an automatic reversal request. "
     "Reversals are returned to the original payment method within 3-5 business days. Share the reversal reference with "
     "the customer and escalate to the Payments team if the money has not returned after 7 days."),
    ("Refund policy and timelines", "policy",
     "Refunds are issued to the original payment method. Approved refunds take 5-7 business days to reflect on the customer's "
     "statement. Subscription refunds are available within 14 days of an unexpected renewal. Always confirm the refund "
     "reference number and expected date in your reply. Refunds delayed beyond 10 days must be escalated to Billing."),
    ("Account locked or cannot log in", "faq",
     "When a customer cannot log in, verify their identity and check whether the account is locked after repeated failed "
     "attempts. Unlock the account, send a password reset link and confirm the OTP email was delivered. If the unlock email "
     "never arrives, check spam filters and resend. Escalate suspected account takeover or hacking to IT Security immediately."),
    ("Delivery delays and wrong items", "sop",
     "For delayed deliveries, check courier tracking and identify where the shipment is stuck. For a wrong item delivered, "
     "arrange a free pick-up and ship the correct item with priority. Share new tracking details and a firm delivery date. "
     "Repeated delivery failures for the same customer must be flagged to the Logistics team lead."),
    ("Subscription renewal and invoices", "faq",
     "Customers are notified by email 7 days before a subscription renews. If the notification was not received, offer a refund "
     "and re-send the invoice. Invoice corrections such as billing address changes can be made by Billing within 2 business days. "
     "Customers can download invoices from the Billing section of their account."),
    ("App crashes and slow performance", "faq",
     "Ask the customer for the app version, device and the exact step where the crash happens. Recommend updating to the latest "
     "version and clearing the cache. If the problem persists, collect logs and open an engineering ticket. During peak hours "
     "slow page loads are tracked by the Platform team - share the status page and an estimated recovery time."),
]


def has_users() -> bool:
    return db.session.query(User.id).first() is not None


def _ensure_users(tenant):
    """Create the demo accounts (idempotent) and return them grouped by role."""
    wanted = [(role.value, f"{role.value}@demo.cx", f"Demo {role.value.replace('_', ' ').title()}") for role in UserRole]
    wanted += [("agent", "agent2@demo.cx", "Sam Rivera")]
    wanted += [("customer", f"customer{i}@demo.cx", name) for i, name in
               enumerate(["Priya Nair", "Daniel Okafor", "Mei Tanaka", "Lucas Meyer", "Fatima Khan"], start=2)]

    created = {"customers": [], "agents": []}
    for role, email, full_name in wanted:
        user = User.query.filter_by(email=email).first()
        if user is None:
            user = User.create(email=email, password=DEMO_PASSWORD, role=role, full_name=full_name, tenant_id=tenant.id)
        if role == "customer":
            created["customers"].append(user)
        elif role == "agent":
            created["agents"].append(user)
    return created


def _seed_feedback(rng, tenant, users, count=90):
    from app.services.nlp import analyze_text
    from app.services.pipeline import apply_analysis, sla_hours

    now = datetime.utcnow()
    customers = users["customers"]
    weights = [5] + [2] * (len(customers) - 1)  # the primary demo customer gets the most history
    sources = ["api", "csv", "email", "chat", "social_media", "call_transcript", "crm"]

    for _ in range(count):
        text = rng.choice(SAMPLE_FEEDBACK)
        created = now - timedelta(minutes=rng.randint(30, 29 * 24 * 60))
        feedback = Feedback(
            tenant_id=tenant.id,
            user_id=rng.choices(customers, weights=weights)[0].id,
            source=rng.choice(sources),
            raw_text=text,
            cleaned_text=text,
            language="en",
            created_at=created,
            updated_at=created,
        )
        db.session.add(feedback)
        db.session.flush()

        ticket = apply_analysis(feedback, analyze_text(text))
        if ticket is None:
            continue

        # Age the ticket so dashboards show a realistic mix of open / escalated / resolved work
        ticket.created_at = ticket.updated_at = created
        ticket.estimated_resolution_at = created + timedelta(hours=sla_hours(ticket.severity))
        age_days = (now - created).total_seconds() / 86400
        if rng.random() < min(0.85, age_days / 12):
            ticket.status = "resolved"
            ticket.resolved_at = min(created + timedelta(hours=rng.uniform(1, 72)), now - timedelta(minutes=5))
            ticket.resolution = "Investigated and resolved by the support team; customer notified."
        elif ticket.severity == "HIGH" and rng.random() < 0.3:
            ticket.status = "escalated"
        elif ticket.status != "escalated":
            ticket.status = rng.choice(["open", "open", "in_progress"])
    db.session.commit()


def _seed_kb(tenant):
    from app.services.rag.rag_service import split_text

    for title, doc_type, content in KB_DOCS:
        digest = hashlib.sha256(content.encode()).hexdigest()
        if KnowledgeBaseDoc.query.filter_by(content_hash=digest).first():
            continue
        db.session.add(KnowledgeBaseDoc(
            tenant_id=tenant.id, doc_id=str(uuid.uuid4()), title=title, doc_type=doc_type,
            chunk_count=len(split_text(content)), content_hash=digest, content=content,
        ))
    db.session.commit()


def seed_demo_data(force: bool = False):
    """Create demo users, feedback + tickets, knowledge-base articles and churn scores."""
    from app.services.predictions import compute_churn_scores

    rng = random.Random(42)
    tenant = Tenant.get_default()
    users = _ensure_users(tenant)
    db.session.commit()

    if force or db.session.query(Feedback.id).first() is None:
        _seed_feedback(rng, tenant, users)
    _seed_kb(tenant)
    compute_churn_scores(tenant.id)
    logger.info("Demo data ready - log in with <role>@demo.cx / %s", DEMO_PASSWORD)
