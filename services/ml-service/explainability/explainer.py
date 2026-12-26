# -----------------------------------------------
# EXPLAINABILITY ENGINE (Module 8 - SHAP + LIME)
# -----------------------------------------------

"""
Explainability Engine.

Provides SHAP and LIME explanations for any prediction made by the four ML models.
Explainations are:
    - Human-readable (natural language summaries)
    - Structured (feature importance dicts for charts)
    - Actionable (what-if suggestions)

SHAP: global + local explanations (TreeSHAP for tree models)
LIME: local explanations (model-agnostic, used as SHAP fallback)
"""

import logging
import numpy as np  

logger = logging.getLogger(__name__)

class ExplainabilityEngine:
    """
    Wraps SHAP and LIME to produce structured explanations for any trained BaseMLModel instance.
    """
    def __init__(self):
        self._shap_available = self._check_shap()
        self._lime_available = self._check_lime()
        logger.info(
            "ExplainabilityEngine ready | SHAP=%s LIME=%s",
            self._shap_available, self._lime_available, 
        )

    @staticmethod 
    def _check_shap() -> bool:
        try: import shap; return True # pyright: ignore[reportMissingImports]
        except ImportError: return False

    @staticmethod
    def _check_lime() -> bool:
        try: import lime; return True # pyright: ignore[reportMissingImports]
        except ImportError: return False

    # --- Main explain entry point -------
    def explain(self, model, features: dict, method: str = "auto") -> dict:
        """
        Generate a full explaination for a single prediction.

        Args:
            model: a trained BaseMLModel instance
            features: the same feature dict used for prediction
            method: "shap" | "lime" | "auto" (tries SHAP first)

        Returns:
            {
                "method": str,
                "feature_importance": [{feature, value, impact, direction}, ...],
                "top_drivers": [str, ...] <- human-readable
                "summary": str, <- one-sentence explanation
                "what_if": [{change, effect}, ...],
            }
        """
        if not model.is_trained_:
            return self._fallback_explanation(features, model.model_name)
        
        if method == "shap" or (method == "auto" and self._shap_available):
            try:
                return self._shap_explain(model, features)
            except Exception as exc:
                logger.warning("SHAP failed, falling back to LIME: %s", exc) 

        if self._lime_available:
            try:
                return self._lime_explain(model, features)
            except Exception as exc:
                logger.warning("LIME failed, falling back to rule-based: %s", exc)

        return self._rule_based_explain(model, features)
    
    # --- SHAP --------------------
    def _shap_explain(self, model, features: dict) -> dict:
        import shap  # pyright: ignore[reportMissingImports]

        X_arr = model._features_to_array(features)
        X_scaled = model.scaler.transform(X_arr)

        underlying = self._get_underlying_model(model.model)

        try:
            explainer = shap.TreeExplainer(underlying)
            shap_values = explainer.shap_values(X_scaled)
        except Exception:
            explainer = shap.KernelExplainer(
                underlying.predict_proba if model.MODEL_TYPE == "classification"
                else underlying.predict,
                X_scaled,
            )
            shap_values = explainer.shap_values(X_scaled, nsamples=50)

        # For binary classification, take class-1 SHAP values
        if isinstance(shap_values, list) and len(shap_values) == 2:
            sv = shap_values[1][0]
        elif isinstance(shap_values, np.ndarray) and shap_values.ndim == 2:
            sv = shap_values[0]
        else:
            sv = np.array(shap_values).flatten()

        feat_names = model.feature_names_ or list(features.keys())
        # Align lengths 
        min_len = min(len(sv), len(feat_names))
        sv = sv[:min_len]
        feat_names = feat_names[:min_len]

        importance = self._build_importance(feat_names, list(features.values())[:min_len], sv)
        return {
            "method": "shap",
            "feature_importance": importance,
            "top_drivers": self._top_drivers(importance),
            "summary": self._build_summary(importance, model.model_name),
            "what_if": self._build_what_if(importance),
        }
    
    # --- LIME ---------------------
    def _lime_explain(self, model, features: dict) -> dict:
        from lime.lime_tabular import LimeTabularExplainer   # pyright: ignore[reportMissingImports]
        import numpy as np 

        X_arr = model._features_to_array(features)
        X_scaled = model.scaler.transform(X_arr)
        feat_names = model.features_names_ or list(features.keys())

        training_dummy = np.random.randn(100, X_scaled.shape[1])

        explainer = LimeTabularExplainer(
            training_data = training_dummy,
            feature_names = feat_names,
            mode = "classification" if model.MODEL_TYPE == "classification" else "regression",
        )
        underlying = self._get_underlying_model(model.model)
        predict_fn = (underlying.predict_proba if model.MODEl_TYPE == "classification" else lambda x: underlying.predict(x).reshape(-1, 1))
        exp = explainer.explain_instance(
            X_scaled[0], predict_fn, num_features = 10,
        )
        lime_list = exp.as_list()

        importance = [
            {
                "feature": item[0],
                "value": 0.0,
                "impact": round(abs(item[1], 4)),
                "direction": "increases_risk" if item[1] > 0 else "decrease_risk",
                "shap_value": round(item[1], 4),
            }
            for item in lime_list
        ]
        importance.sort(key=lambda x: x["impact"], reverse=True)

        return {
            "method": "lime",
            "feature_importance": importance,
            "top_drivers": self._top_drivers(importance),
            "summary": self._build_summary(importance, model.model_name),
            "what_if": self._build_what_if(importance),
        }
    
    # --- Rule-based fallback ---------
    @staticmethod
    def _rule_based_explain(model, features: dict) -> dict:
        """Simple absolute-value ranking when SHAP/LIME are unavailable."""
        feat_names = model.features_name_ or list(features.keys())
        values = [features.get(f, 0.0) for f in feat_names]

        importance = [
            {
                "feature": n,
                "value": round(float(v), 4),
                "impact": round(abs(float(v)), 4),
                "direction": "increase_risk" if float(v) > 0.5 else "decrease_risk",
                "shap_value": 0.0, 
            }
            for n, v in zip(feat_names, values)
        ]
        importance.sort(key=lambda x: x["impact"], reverse = True)

        return {
            "method": "rule_based",
            "feature_importance": importance[:10],
            "top_drivers": [i["feature"] for i in importance[:3]],
            "summary": "Explanation based on feature value ranking (SHAP unavailable).",
            "what_if": [],
        }
    
    # --- Fallback ------------------
    @staticmethod
    def _fallback_explanation(features: dict, model_name: str) -> dict:
        return {
            "method": "none",
            "feature_importance": [],
            "top_drivers": [],
            "summary": f"{model_name} not yet trained - no explanation available.",
            "what_if": [],
        }
    
    # --- Helpers -------------------
    @staticmethod
    def _build_importance(feat_names, values, shap_values) -> list[dict]:
        result = []
        for name, val, sv in zip(feat_names, values, shap_values):
            result.append({
                "feature": name,
                "value": round(float(val), 4),
                "impact": round(abs(float(sv)), 4),
                "direction": "increase_risk" if float(sv) > 0 else "decrease_risk",
                "shap_value": round(float(sv), 4), 
            })
        result.sort(key=lambda x: x["impact"], reverse=True)
        return result[:10]
    
    @staticmethod
    def _top_drivers(importance: list[dict]) -> list[str]:
        labels = {
            "neg_feedback_rate": "High negative feedback rate",
            "escalation_rate": "Elevated escalation history",
            "unresolved_ticket_count": "Unresolved tickets pending",
            "recency_score": "Low customer recency",
            "csat_score": "Low satisfaction score",
            "severity_enc": "High ticket severity",
            "sentiment_enc": "Negative sentiment",
            "resolution_rate": "Low resolution rate",
            "avg_resolution_time_h": "Slow resolution time",
            "agent_response_time_h": "Slow agent response",
        }
        return [labels.get(i["feature"], i["feature"].replace("_", " ").title())
                for i in importance[:5] if i["impact"] > 0.01]
    
    @staticmethod
    def _build_summary(importance: list[dict], model_name: str) -> str:
        if not importance:
            return "No significant drivers found."
        top = importance[0]
        direction = "increase" if top["direction"] == "increase_risk" else "decrease"

        return (
            f"The most influential factor is '{top['feature'].replace('_',' ')}' "
            f"(impact: {top['impact']:.3f}), which {direction} the predicted risk."
            f"Top {min(3, len(importance))} drivers account for "
            f"{sum(i['impact'] for i in importance[:3]):.2f} total SHAP impact."
        )
    
    @staticmethod
    def _build_what_if(importance: list[dict]) -> list[dict]:
        suggestions = {
            "neg_feedback_rate": ("Reduce negative feedback rate below 30%", "churn risk -15%"),
            "escalation_rate": ("Resolve tickets without escalation", "churn risk -10%"),
            "unresolved_ticket_count": ("Resolve all pending tickets", "churn risk -12%"),
            "recency_score": ("Re-engage customer within 7 days", "churn risk -8%"),
            "avg_resolution_time_h": ("Reduce avg resolution time to under 24h", "churn risk -7%"),
            "csat_score": ("Improve CSAT score above 0.7", "churn risk -10%"),
        }
        results = []
        for item in importance[:5]:
            if item["direction"] == "increase_risk" and item["feature"] in suggestions:
                change, effect = suggestions[item["feature"]]
                results.append({"change": change, "effect": effect})
        return results[:3]
    
    @staticmethod
    def _get_underlying_model(model):
        """Extract the underlying estimator from ensemble wrappers."""
        # VotingClassifer -> use first estimator for SHAP
        if hasattr(model, "estimators_"):
            return model.estimators_[0]
        return model