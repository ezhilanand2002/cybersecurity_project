"""Metrics utility module for evaluating classification models."""

import logging
from typing import Dict, Any, List, Union
import numpy as np
from sklearn.metrics import (
    accuracy_score,
    precision_recall_fscore_support,
    confusion_matrix,
    classification_report
)

logger = logging.getLogger(__name__)
if not logger.handlers:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s")


def calculate_metrics(
    y_true: Union[List[int], np.ndarray],
    y_pred: Union[List[int], np.ndarray],
    labels: Union[List[str], List[int]] = None
) -> Dict[str, Any]:
    """Calculate accuracy, precision, recall, F1 (macro and weighted), and confusion matrix.

    Args:
        y_true: True class labels.
        y_pred: Predicted class labels.
        labels: Optional label names or list of unique label IDs.

    Returns:
        Dict containing accuracy, precision_macro, recall_macro, f1_macro,
        precision_weighted, recall_weighted, f1_weighted, confusion_matrix, and report.
    """
    accuracy = float(accuracy_score(y_true, y_pred))
    
    p_macro, r_macro, f1_mac, _ = precision_recall_fscore_support(
        y_true, y_pred, average="macro", zero_division=0
    )
    p_weight, r_weight, f1_weight, _ = precision_recall_fscore_support(
        y_true, y_pred, average="weighted", zero_division=0
    )
    
    cm = confusion_matrix(y_true, y_pred)
    report = classification_report(y_true, y_pred, target_names=[str(l) for l in labels] if labels else None, zero_division=0)

    metrics_dict = {
        "accuracy": round(accuracy, 4),
        "precision_macro": round(float(p_macro), 4),
        "recall_macro": round(float(r_macro), 4),
        "f1_macro": round(float(f1_mac), 4),
        "precision_weighted": round(float(p_weight), 4),
        "recall_weighted": round(float(r_weight), 4),
        "f1_weighted": round(float(f1_weight), 4),
        "confusion_matrix": cm.tolist(),
        "classification_report": report
    }
    
    logger.info(
        f"Evaluation Metrics - Acc: {metrics_dict['accuracy']:.4f} | "
        f"F1 (macro): {metrics_dict['f1_macro']:.4f} | "
        f"F1 (weighted): {metrics_dict['f1_weighted']:.4f}"
    )
    return metrics_dict


def print_metrics_summary(metrics: Dict[str, Any], model_name: str = "Model") -> None:
    """Print a clean metrics summary table to log/console.

    Args:
        metrics: Dictionary returned by calculate_metrics.
        model_name: Name of the model evaluated.
    """
    summary = (
        f"\n=================== {model_name} Evaluation ===================\n"
        f"Accuracy          : {metrics['accuracy']:.4f}\n"
        f"Precision (Macro) : {metrics['precision_macro']:.4f}\n"
        f"Recall (Macro)    : {metrics['recall_macro']:.4f}\n"
        f"F1 Score (Macro)  : {metrics['f1_macro']:.4f}\n"
        f"F1 Score (Weight) : {metrics['f1_weighted']:.4f}\n"
        f"-----------------------------------------------------------\n"
        f"Classification Report:\n{metrics['classification_report']}\n"
        f"Confusion Matrix:\n{np.array(metrics['confusion_matrix'])}\n"
        f"==========================================================="
    )
    logger.info(summary)
