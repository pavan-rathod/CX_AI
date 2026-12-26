"""
Rule-based root-cause analysis: department, root cause, severity and intent.

Mirrors the output of services/nlp-service/models/root_cause so the backend can
run stand-alone. Keyword weights: 2 = strong signal, 1 = generic signal.
"""
import re

_TOKEN_RE = re.compile(r"[a-z]+(?:'[a-z]+)?")

# Order matters: on a tie the earlier department wins.
_DEPARTMENTS = {
    "Payments": {"payment": 2, "paid": 1, "deducted": 2, "charged": 1, "transaction": 2, "card": 1, "upi": 2,
                 "checkout": 1, "wallet": 1, "declined": 2, "debited": 2, "gateway": 2},
    "Billing": {"invoice": 2, "invoices": 2, "billing": 2, "subscription": 2, "renewed": 2, "renew": 2,
                "renewal": 2, "refund": 2, "refunds": 2, "price": 1, "overcharged": 2, "bill": 1, "plan": 1},
    "Logistics": {"delivery": 2, "delivered": 2, "shipping": 2, "shipment": 2, "package": 1, "courier": 2,
                  "order": 1, "logistics": 2, "tracking": 1, "packaging": 1, "warehouse": 1, "item": 1},
    "IT/Security": {"login": 2, "log": 0, "password": 2, "locked": 2, "unlock": 2, "otp": 2, "crash": 2,
                    "crashed": 2, "app": 1, "website": 2, "slow": 1, "timeout": 2, "timing": 1, "error": 1,
                    "bug": 2, "download": 1, "account": 1, "hacked": 2, "security": 2, "loading": 1, "button": 1},
    "Customer Support": {"support": 1, "agent": 1, "callback": 2, "response": 1, "reply": 1, "waiting": 1,
                         "waited": 1, "care": 1, "helpdesk": 2, "ticket": 1, "call": 1, "rude": 2},
    "Product Quality": {"broke": 2, "broken": 2, "quality": 2, "defect": 2, "defective": 2, "damaged": 2,
                        "faulty": 2, "product": 1, "wrong": 0, "malfunction": 2},
}
_PHRASES = {  # phrase -> (department, weight)
    "log in": ("IT/Security", 3), "sign in": ("IT/Security", 3), "wrong item": ("Logistics", 3),
    "customer care": ("Customer Support", 1),
}

_CRITICAL_WORDS = {"fraud", "scam", "stolen", "unauthorized", "unauthorised", "hacked", "lawsuit", "legal", "breach", "police"}
_ESCALATING_WORDS = {"worst", "unacceptable", "terrible", "horrible", "cancel", "cancelled", "refund", "deducted",
                     "twice", "again", "week", "weeks", "months", "ridiculous", "pathetic", "angry", "furious"}
_PRODUCTS = ("app", "website", "dashboard", "subscription", "invoice", "card", "order", "delivery", "account",
             "refund", "packaging", "product")


def _tokens(text: str):
    return _TOKEN_RE.findall(text.lower().replace("’", "'"))


def classify(text: str, sentiment_label: str = "NEUTRAL", sentiment_score: float = 0.5) -> dict:
    lowered = text.lower()
    tokens = _tokens(text)
    token_set = set(tokens)

    scores = {dept: 0 for dept in _DEPARTMENTS}
    matched = {dept: [] for dept in _DEPARTMENTS}
    for dept, words in _DEPARTMENTS.items():
        for word, weight in words.items():
            if weight and word in token_set:
                scores[dept] += weight
                matched[dept].append(word)
    for phrase, (dept, weight) in _PHRASES.items():
        if phrase in lowered:
            scores[dept] += weight
            matched[dept].append(phrase)

    best = max(scores.values())
    department = next((d for d in _DEPARTMENTS if scores[d] == best), "Customer Support") if best > 0 else "Customer Support"

    root_cause = _root_cause(department, lowered, token_set, sentiment_label)
    severity = _severity(sentiment_label, sentiment_score, token_set)
    intent = _intent(text, tokens, sentiment_label)
    product = next((p.title() for p in _PRODUCTS if p in token_set), None)

    total = sum(v for v in scores.values() if v > 0) or 1
    topics = [
        {"topic": dept, "keywords": matched[dept][:5], "weight": round(scores[dept] / total, 3)}
        for dept in sorted(scores, key=scores.get, reverse=True) if scores[dept] > 0
    ][:3]

    return {
        "root_cause": root_cause,
        "product_mentioned": product,
        "department": department,
        "severity": severity,
        "intent": intent,
        "entities": [],
        "topics": topics,
    }


def _root_cause(department, lowered, tokens, sentiment_label):
    if sentiment_label == "POSITIVE":
        return "Positive experience"
    if sentiment_label == "NEUTRAL" and department == "Customer Support":
        return "General inquiry"
    if department == "Payments":
        return "Payment deducted without confirmation" if "deducted" in tokens or "debited" in tokens else "Payment processing failure"
    if department == "Billing":
        if tokens & {"subscription", "renewed", "renewal", "renew"}:
            return "Unexpected subscription renewal"
        if tokens & {"invoice", "invoices", "billing", "bill"}:
            return "Invoice / billing data error"
        return "Refund delay"
    if department == "Logistics":
        return "Wrong item delivered" if "wrong item" in lowered else "Delivery or fulfilment issue"
    if department == "IT/Security":
        if tokens & {"login", "locked", "unlock", "password", "otp", "hacked"} or "log in" in lowered or "sign in" in lowered:
            return "Account access issue"
        return "Application stability / performance issue"
    if department == "Product Quality":
        return "Product defect / quality issue"
    return "Slow or missing support response"


def _severity(sentiment_label, score, tokens):
    if sentiment_label != "NEGATIVE":
        return "LOW"
    if tokens & _CRITICAL_WORDS:
        return "CRITICAL"
    escalating = len(tokens & _ESCALATING_WORDS)
    if escalating >= 2 or score >= 0.9:
        return "HIGH"
    return "MEDIUM"


def _intent(text, tokens, sentiment_label):
    token_set = set(tokens)
    if sentiment_label == "NEGATIVE":
        return "refund_request" if token_set & {"refund", "refunds"} else "complaint"
    if sentiment_label == "POSITIVE":
        return "praise"
    first = tokens[0] if tokens else ""
    if "?" in text or first in {"how", "what", "when", "where", "can", "could", "why", "is", "do", "does"}:
        return "inquiry"
    return "general_feedback"
