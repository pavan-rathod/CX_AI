# ---------------------------------
# FEATURE ENGINEERING (Module 8)
# ---------------------------------

"""
Feature Engineering - Module 8.

Transforms raw feedback + ticket data into ML-ready feature vectors.
All four predictive models (churn, escalation, CSAT, resolution_time)
share the same feature builder but use different subsets.

Feature groups:
    A. Sentiment features - from NLP pipeline output
    B. Behavioural features - complaint frequency, recency, escalation history
    C. Ticket features - severity, department, open duration
    D. Temporal features - day-of-week, hour, month patterns

Each method returns a plain Python dict; the model classes convert them to numpy arrays / DataFrames as needed.
"""

import math 
import logging
from datetime import datetime, timezone
from typing import Optional

import numpy as np 
import pandas as pd 

logger = logging.getLogger(__name__)

# --- Sentiment encoding map -------
_SENTIMENT_ENC = {"POSITIVE": 1.0, "NEUTRAL": 0.5, "NEGATIVE": 0.0}
_EMOTION_ENC = {
    "happiness": 1.0, "excitement": 0.9, "satisfaction": 0.8,
    "neutral": 0.5, "disappointment": 0.3, "frustration": 0.2,
    "anger": 0.1, "urgency": 0.05,
}
_SEVERITY_ENC = {"LOW": 0.25, "MEDIUM": 0.5, "HIGH": 0.75, "CRITICAL": 1.0}
_DEPT_ENC = {
    "Customer Support": 0, "Payments": 1, "Billing": 2,
    "Logistics": 3, "IT/Security": 4, "Product": 5,
}

class FeatureBuilder:
    """
    Stateless feature builder - all methods are pure functions that
    accept dicts and return dicts of named float features.
    """

    # --- Churn features ----------
    @staticmethod
    def build_churn_features(user_stats: dict) -> dict: 
        """
        Build feature vector for churn prediction.

        Expected input keys (all optional with sensible defaults):
            avg_sentiment_score, negative_feedback_count, total_feedback_count,
            escalation_count, unresolved_ticket_count, resolved_ticket_count,
            avg_resolution_time_hours, days_since_last_contact,
            days_since_first_contact, complaint_rate_7d, complaint_rate_30d,
            avg_emotion_score, critical_ticket_count, csat_score
        """
        total = max(user_stats.get("total_feedback_count", 0), 1)
        neg_count = user_stats.get("negative_feedback_count", 0)
        resolved = max(user_stats.get("resolved_ticket_count", 0), 1)
        unresolved = user_stats.get("unresolved_ticket_count", 0)

        neg_rate = neg_count / total 
        resolution_rate = resolved / max(resolved + unresolved, 1)
        escalation_rate = user_stats.get("escalation_count", 0) / max(total, 1)
        recency_days = user_stats.get("days_since_last_contact", 30)
        recency_score = math.exp(-recency_days / 30.0)      # higher = more recent 

        return {
            # Sentiment signals 
            "avg_sentiment_score": float(user_stats.get("avg_sentiment_score", 0.5)),
            "neg_feedback_rate": round(neg_rate, 4),
            "avg_emotion_score": float(user_stats.get("avg_emotion_score", 0.5)),

            # Complaint behaviour 
            "total_feedback_count": float(total),
            "complaint_rate_7d": float(user_stats.get("complaint_rate_7d", 0)),
            "complaint_rate_30d": float(user_stats.get("complaint_rate_30d", 0)),
            "escalation_count": float(user_stats.get("escalation_count", 0)),
            "escalation_rate": round(escalation_rate, 4),
            "critical_ticket_count": float(user_stats.get("critical_ticket_count", 0)),

            # Resolution signals
            "resolution_rate": round(resolution_rate, 4),
            "unresolved_ticket_count": float(unresolved),
            "avg_resolution_time_h": float(user_stats.get("avg_resolution_time_hours", 24)),

            # Recency / tenure
            "recency_score": round(recency_score, 4),
            "days_since_last_contact": float(recency_days),
            "tenure_days": float(user_stats.get("days_since_first_contact", 1)),

            # Satisfaction
            "csat_score": float(user_stats.get("csat_score", 0.5)),
        }
    
    @staticmethod
    def churn_feature_names() -> list[str]:
        return [
            "avg_sentiment_score", "neg_feedback_rate", "avg_emotion_score",
            "total_feedback_count", "complaint_rate_7d", "complaint_rate_30d",
            "escalation_count", "escalation_rate", "critical_ticket_count",
            "resolution_rate", "unresolved_ticket_count", "avg_resolution_time_h",
            "recency_score", "days_since_last_contact", "tenure_days", "csat_score",
        ]
    
    # --- Escalation features -----
    @staticmethod
    def build_escalation_features(ticket_data: dict) -> dict:
        """
        Build feature vector for escalation prediction from a single ticket.

        Expected keys:
            sentiment_score, sentiment_label, emotion, severity, department,
            word_count, hour_of_day, day_of_week, agent_response_time_hours,
            previous_escalation, ticket_age_hours, has_unresolved_similar
        """
        sentiment_enc = _SENTIMENT_ENC.get(
            ticket_data.get("sentiment_label", "NEUTRAL"), 0.5
        )
        emotion_enc = _EMOTION_ENC.get(
            ticket_data.get("emotion", "neutral"), 0.5 
        )
        severity_enc = _SENTIMENT_ENC.get(
            ticket_data.get("severity", "MEDIUM"), 0.5 
        )
        dept_enc = _DEPT_ENC.get(
            ticket_data.get("department", "Customer Support"), 0 
        )
        hour = ticket_data.get("hour_of_day", 12) 
        is_after_hours = 1.0 if (hour >=18 or hour <=8 ) else 0.0 

        return {
            "sentiment_score": float(ticket_data.get("sentiment_score", 0.5)),
            "sentiment_enc": sentiment_enc,
            "emotion_enc": emotion_enc,
            "severity_enc": severity_enc,
            "department_enc": float(dept_enc),
            "word_count": float(ticket_data.get("word_count", 20)),
            "hour_of_day": float(hour),
            "day_of_week": float(ticket_data.get("day_of_week", 1)),
            "is_after_hours": is_after_hours,
            "agent_response_time_h": float(ticket_data.get("agent_response_time_hours", 1)),
            "previous_escalations": float(ticket_data.get("previous_escalations", 0)),
            "ticket_age_hours": float(ticket_data.get("ticket_age_hours", 0)),
            "has_unresolved_similar": float(ticket_data.get("has_unresolved_similar", 0)),
        }
    
    @staticmethod
    def escalation_feature_names() -> list[str]:
        return [
            "sentiment_score", "sentiment_enc", "emotion_enc", "severity_enc",
            "department_enc", "word_count", "hour_of_day", "day_of_week",
            "is_after_hours", "agent_response_time_h", "previous_escalations",
            "ticket_age_hours", "has_unresolved_similar",
        ]
    
    # --- CSAT features -----------
    @staticmethod
    def build_csat_features(ticket_data: dict) -> dict:
        """
        Predict post-resolution CSAT score (0-1) from ticket metadata.
        """
        severity_enc = _SEVERITY_ENC.get(
            ticket_data.get("severity", "MEDIUM"), 0.5 
        )
        emotion_enc = _EMOTION_ENC.get(
            ticket_data.get("emotion", "neutral"), 0.5 
        )

        return {
            "sentiment_score": float(ticket_data.get("sentiment_score", 0.5)),
            "emotion_enc": emotion_enc,
            "severity_enc": severity_enc,
            "resolution_time_hours": float(ticket_data.get("resolution_time_hours", 24)),
            "agent_response_time_h": float(ticket_data.get("agent_response_time_hours", 1)),
            "num_comments": float(ticket_data.get("num_comments", 0)),
            "was_escalated": float(ticket_data.get("was_escalated", 0)),
            "resolution_length": float(ticket_data.get("resolution_length", 0)),
            "word_count": float(ticket_data.get("word_count", 20)),
            "previous_csat": float(ticket_data.get("previous_csat", 0.5)),
        }
    
    @staticmethod
    def csat_feature_names() -> list[str]:
        return [
            "sentiment_score", "emotion_enc", "severity_enc",
            "resolution_time_hours", "agent_response_time_h",
            "num_comments", "was_escalated", "resolution_length",
            "word_count", "previous_csat",
        ]
    
    # --- Resolution time features -----
    @staticmethod
    def build_resolution_time_features(ticket_data: dict) -> dict:
        severity_enc = _SENTIMENT_ENC.get(
            ticket_data.get("severity", "MEDIUM"), 0.5 
        )
        dept_enc = _DEPT_ENC.get(
            ticket_data.get("department", "Customer Support"), 0  
        )

        return {
            "severity_enc": severity_enc,
            "department_enc": float(dept_enc),
            "sentiment_score": float(ticket_data.get("sentiment_score", 0.5)),
            "word_count": float(ticket_data.get("word_count", 20)),
            "hour_of_day": float(ticket_data.get("hour_of_day", 12)),
            "day_of_week": float(ticket_data.get("day_of_week", 1)),
            "previous_escalations": float(ticket_data.get("previous_escalations", 0)),
            "agent_workload": float(ticket_data.get("agent_workload", 5)),
            "has_unresolved_similar": float(ticket_data.get("has_unresolved_similar", 0)),
        }
    
    @staticmethod
    def resolution_time_feature_names() -> list[str]:
        return [
            "severity_enc", "department_enc", "sentiment_score",
            "word_count", "hour_of_day", "day_of_week",
            "previous_escalation", "agent_workload", "has_unresolved_similar",
        ]
    
    # --- Synthetic data generator (for demo / testing) ----
    @staticmethod
    def generate_synthetic_training_data(n_samples: int = 500, task: str = "churn") -> pd.DataFrame:
        """
        Generates realistic synthetic training data for a given task.
        Used when no real historical data is available (Phase 1 bootstrap).
        """
        import numpy as np 
        np.random.seed(42)
        n = n_samples

        if task == "churn":
            df = pd.DataFrame({
                "avg_sentiment_score": np.random.beta(2, 3, n),
                "neg_feedback_rate": np.random.beta(3, 2, n),
                "avg_emotion_score": np.random.beta(2, 2, n),
                "total_feedback_count": np.random.poisson(8, n).astype(float),
                "complaint_rate_7d": np.random.exponential(0.3, n),
                "complaint_rate_30d": np.random.exponential(0.5, n),
                "escalation_count": np.random.poisson(1, n).astype(float),
                "escalation_rate": np.random.beta(1, 5, n),
                "critical_ticket_count": np.random.poisson(0.3, n).astype(float),
                "resolution_rate": np.random.beta(4, 2, n),
                "unresolved_ticket_count": np.random.poisson(1, n).astype(float),
                "avg_resolution_time_h": np.random.exponential(20, n),
                "recency_score": np.random.beta(2, 2, n),
                "days_since_last_contact": np.random.exponential(15, n),
                "tenure_days": np.random.exponential(180, n),
                "csat_score": np.random.beta(3, 2, n),
            })
            # Churn label - higher neg_rate + low recency + low resolution -> churn
            churn_score = (
                0.40 * df["neg_feedback_rate"] + 
                0.25 * (1 - df["recency_score"]) + 
                0.20 * (1 - df["resolution_rate"]) + 
                0.10 * df["escalation_rate"] + 
                0.05 * (1 - df["csat_score"])
            )
            df["churned"] = (churn_score + np.random.normal(0, 0.08, n) > 0.45).astype(int)

        elif task == "escalation":
            df = pd.DataFrame({
                "sentiment_score": np.random.beta(2, 3, n),
                "sentiment_enc": np.random.choice([0.0, 0.5, 1.0], n),
                "emotion_enc": np.random.beta(2, 2, n),
                "severity_enc": np.random.choice([0.25,0.5,0.75,1.0], n),
                "department_enc": np.random.randint(0, 6, n).astype(float),
                "word_count": np.random.poisson(25, n).astype(float),
                "hour_of_day": np.random.randint(0, 24, n).astype(float),
                "day_of_week": np.random.randint(0, 7, n).astype(float),
                "is_after_hours": np.random.binomial(1, 0.3, n).astype(float),
                "agent_response_time_h": np.random.exponential(3, n),
                "previous_escalation": np.random.poisson(0.5, n).astype(float),
                "ticket_age_hours": np.random.exponential(12, n),
                "has_unresolved_similar": np.random.binomial(1, 0.25, n).astype(float),
            })
            esc_score = (
                0.35 * (1 - df["sentiment_scr"]) + 
                0.25 * df["severity_enc"] + 
                0.20 * df["previous_escalation"].clip(0,3)/3 + 
                0.10 * df["is_after_hours"] + 
                0.10 * (df["agent_response_time_h"].clip(0,12)/12)
            )
            df["escalated"] = (esc_score + np.random.normal(0, 0.07, n) > 0.40).astype(int)

        elif task == "csat":
            df = pd.DataFrame({
                "sentiment_score": np.random.beta(2, 2, n),
                "emotion_enc": np.random.beta(2, 2, n),
                "severity_enc": np.random.choice([0.25,0.5,0.75,1.0], n),
                "resolution_time_hours": np.random.exponential(20, n),
                "agent_response_time_h": np.random.exponential(3, n), 
                "num_comments": np.random.poisson(2, n).astype(float),
                "was_escalated": np.random.binomial(1, 0.2, n).astype(float),
                "resolution_length": np.random.poisson(100, n).astype(float), 
                "word_count": np.random.poisson(25, n).astype(float),
                "previous_csat": np.random.beta(3, 2, n),
            })
            csat = (
                0.35 * df["sentiment_score"] + 
                0.25 * df["previous_csat"] + 
                0.20 * (1 - df["severity_enc"]) +
                0.10 * (1 - (df["resolution_time_hours"].clip(0,72)/72)) + 
                0.10 * (1 - df["was_escalated"])
            ).clip(0, 1)
            df["csat_score"] = csat + np.random.normal(0, 0.05, n)
            df["csat_score"] = df["csat_score"].clip(0, 1)

        elif task == "resolution_time":
            df = pd.DataFrame({
                "severity_enc": np.random.choice([0.25,0.5,0.75,1.0], n), 
                "department_enc": np.random.randint(0, 6, n).astype(float),
                "sentiment_score": np.random.beta(2, 2, n),
                "word_count": np.random.poisson(25, n).astype(float),
                "hour_of_day": np.random.randint(0, 24, n).astype(float), 
                "day_of_week": np.random.randint(0, 7, n).astype(float), 
                "previous_escalations": np.random.poisson(0.5, n).astype(float), 
                "agent_workload": np.random.poisson(5, n).astype(float),
                "has_unresolved_similar": np.random.binomial(1, 0.25, n).astype(float), 
            })
            base_hours = (
                6 + 
                24 * df["severity_enc"] + 
                8 * df["department_enc"] / 5 + 
                12 * df["previous_escalations"].clip(0,3) + 
                4 * df["agent_workload"] / 10
            )
            df["resolution_hours"] = (base_hours + np.random.exponential(8, n)).clip(1, 168)
        else:
            raise ValueError(f"Unknown task: {task}")
        
        return df 