"""
Evaluation metrics helpers for ML models.

Provides:
    - Classification report builder
    - Regression report builder
    - Model comparison table
    - Drift detection (compares current vs baseline metrics)
"""
import logging
import numpy as np
from typing import Union

logger = logging.getLogger(__name__)

# --- Classification ----------------
def classification_report_dict(y_true, y_pred, y_proba=None) -> dict:
    """
    Build a comprehensive classification evaluation dict.
    Works without sklearn imports failing in restricted envs.
    """
    from sklearn.metrics import (
        accuracy_score, precision_score, recall_score,
        f1_score, roc_auc_score, confusion_matrix, classification_report,
    )
    y_true = np.array(y_true)
    y_pred = np.array(y_pred)

    report = {
        "accuracy": round(float(accuracy_score(y_true, y_pred)), 4),
        "precision": round(float(precision_score(y_true, y_pred, zero_division=0)), 4),
        "recall": round(float(recall_score(y_true, y_pred, zero_division=0)), 4),
        "f1": round(float(f1_score(y_true, y_pred, zero_division=0)), 4),
        "support": int(len(y_true)),
        "positives": int(y_true.sum()),
        "class_report": classification_report(y_true, y_pred, output_dict=True),
    }

    if y_proba is not None:
        try:
            report["roc_auc"] = round(float(roc_auc_score(y_true, y_proba)), 4)
        except Exception:
            pass 

    cm = confusion_matrix(y_true, y_pred)
    if cm.shape == (2, 2):
        tn, fp, fn, tp = cm.ravel()
        report["confusion_matrix"] = {
            "tn": int(tn), "fp": int(fp),
            "fn": int(fn), "tp": int(tp),
        }
        report["specificity"] = round(float(tn / (tn + fp)) if (tn + fp) > 0 else 0.0, 4)
    return report

# --- Regression -------------------
def regression_report_dict(y_true, y_pred) -> dict:
    from sklearn.metrics import (
        mean_absolute_error, mean_squared_error,
        r2_score, mean_absolute_percentage_error,
    )
    y_true = np.array(y_true)
    y_pred = np.array(y_pred)
    mae = mean_absolute_error(y_true, y_pred)
    rmse = np.sqrt(mean_squared_error(y_true, y_pred))
    r2 = r2_score(y_true, y_pred)
    try:
        mape = mean_absolute_percentage_error(y_true, y_pred)
    except Exception:
        mape = None

    return {
        "mae": round(float(mae), 4),
        "rmse": round(float(rmse), 4),
        "r2": round(float(r2), 4),
        "mape": round(float(mape), 4) if mape is not None else None,
        "support": int(len(y_true)),
    }

# --- Drift detection --------------
def detect_drift(baseline: dict, current: dict, threshold: float = 0.05) -> dict:
    """
    Compare current metric dict with baseline.
    Returns a drift report flagging metrics that degraded beyound threshold.
    """
    drift_report = {"drifted": False, "degraded_metrics": [], "details": {}}

    for metric, baseline_val in baseline.items():
        if not isinstance(baseline_val, (int, float)):
            continue
        current_val = current.get(metric)
        if current_val is None:
            continue

        delta = current_val - baseline_val
        # For error metrics (mae, rmse, mape) degradation = increase
        is_error_metric = metric in ("mae", "rmse", "mape")
        degraded = (delta < -threshold) if not is_error_metric else (delta > threshold)

        drift_report["details"]["metric"] = {
            "baseline": round(float(baseline_val), 4),
            "current": round(float(current_val), 4),
            "delta": round(float(delta), 4),
            "degraded": degraded,
        }
        if degraded:
            drift_report["degraded_metrics"].append(metric)
            drift_report["drifted"] = True
    return drift_report

# --- Model Comparison ------------
def compare_models(results: dict) -> list[dict]:
    """
    Given {model_name: metrics_dict, ... }
    Returns a sorted comparison table (best F1 / R2 first).
    """
    rows = []
    for name, metrics in results.items():
        row = {"model": name}
        row.update(metrics)
        rows.append(row)

    # Sort by F1 (classification) or R2 (regression)
    key = "f1" if "f1" in (rows[0] if rows else {}) else "r2"
    rows.sort(key=lambda x: x.get(key, 0), reverse=True)
    return rows

# --- Risk label ------------------
def score_to_risk(score: float) -> str:
    if score >= 0.70: return "HIGH"
    if score >= 0.40: return "MEDIUM"
    return "LOW"

def score_to_pct(score: float) -> str:
    return f"{score * 100:.1f}%"
