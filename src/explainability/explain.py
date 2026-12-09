"""Explainability module providing LIME / SHAP token contribution scores and HTML highlighting."""

import logging
import os
import re
from typing import List, Tuple, Dict, Any, Optional

import numpy as np

logger = logging.getLogger(__name__)
if not logger.handlers:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s")


class TextExplainer:
    """Explainer class providing per-token feature attribution and HTML visualization."""

    def __init__(self, model_dir: str = "models_saved/transformer"):
        self.model_dir = model_dir
        self.prediction_func = None
        self.batch_prediction_func = None
        self._init_predictor()

    def _init_predictor(self) -> None:
        """Initialize integrated Phase 5 4-class predictor first, with legacy fallbacks."""
        try:
            from src.models.severity_inference import get_severity_predictor
            pred = get_severity_predictor()
            self.prediction_func = pred.predict
            self.batch_prediction_func = pred.predict_batch
            logger.info("Loaded Phase 5 integrated 4-class predictor for explainer.")
            return
        except Exception as e:
            logger.warning(f"Could not load Phase 5 predictor for explainer: {e}")

        if os.path.exists(self.model_dir):
            try:
                from src.models.transformer import predict as hf_predict
                self.prediction_func = lambda t: hf_predict(t, model_dir=self.model_dir)
                logger.info(f"Loaded Transformer predictor from {self.model_dir}")
                return
            except Exception as e:
                logger.warning(f"Could not load Transformer for explainer: {e}")

        baseline_dir = "models_saved/baseline"
        if os.path.exists(os.path.join(baseline_dir, "best_model.joblib")):
            try:
                from src.models.baseline import BaselinePipeline
                pipeline = BaselinePipeline()
                self.prediction_func = pipeline.predict
                logger.info("Loaded Baseline predictor for explainer.")
                return
            except Exception as e:
                logger.warning(f"Could not load Baseline for explainer: {e}")

    @staticmethod
    def _bullying_prob(res: Dict[str, Any]) -> float:
        scores = res.get("all_scores", {})
        if "None" in scores:
            return float(1.0 - scores["None"])
        return float(res["confidence"] if res.get("is_bullying", False) else (1.0 - res.get("confidence", 0.5)))

    def explain_tokens_lime(self, text: str) -> List[Tuple[str, float]]:
        """Fast token contribution attribution using single-pass vectorized batch ablation."""
        if not text.strip():
            return []

        words = text.split()
        if not words:
            return []

        if len(words) == 1:
            res = self.prediction_func(text) if self.prediction_func else {}
            p_b = self._bullying_prob(res)
            return [(words[0], float(p_b - 0.5))]

        ablated_texts = [" ".join(words[:i] + words[i + 1:]) or " " for i in range(len(words))]
        if self.batch_prediction_func is not None:
            all_res = self.batch_prediction_func([text] + ablated_texts)
            base_p1 = self._bullying_prob(all_res[0])
            return [
                (words[i], round(float(base_p1 - self._bullying_prob(all_res[i + 1])), 4))
                for i in range(len(words))
            ]

        base_res = self.prediction_func(text) if self.prediction_func else {"confidence": 0.5, "is_bullying": False}
        base_p1 = self._bullying_prob(base_res)
        tokens_weights = []
        for i, word in enumerate(words):
            res = self.prediction_func(ablated_texts[i])
            tokens_weights.append((word, round(float(base_p1 - self._bullying_prob(res)), 4)))
        return tokens_weights


    def _ablation_attribution(self, text: str) -> List[Tuple[str, float]]:
        """Fallback ablation feature attribution: measure confidence delta when token is removed."""
        words = text.split()
        if not words:
            return []

        base_res = self.prediction_func(text)
        base_p1 = base_res["confidence"] if base_res.get("is_bullying", False) else (1.0 - base_res["confidence"])

        tokens_weights = []
        for i, word in enumerate(words):
            ablated_words = words[:i] + words[i+1:]
            ablated_text = " ".join(ablated_words) if ablated_words else " "
            res = self.prediction_func(ablated_text)
            p1_ablated = res["confidence"] if res.get("is_bullying", False) else (1.0 - res["confidence"])
            
            # Weight = Base probability minus ablated probability (positive means word pushed toward bullying)
            weight = base_p1 - p1_ablated
            tokens_weights.append((word, round(float(weight), 4)))

        return tokens_weights


def render_explanation_html(tokens_weights: List[Tuple[str, float]], text: Optional[str] = None) -> str:
    """Render HTML markup highlighting words red (toward bullying) and green (toward non-bullying).

    Args:
        tokens_weights: List of (word_string, weight_float) tuples.
        text: Optional raw input text string.

    Returns:
        HTML string with inline css highlighted token spans.
    """
    if not tokens_weights and text:
        words = text.split()
        tokens_weights = [(w, 0.0) for w in words]

    html_parts = []
    html_parts.append(
        '<div style="font-family: Inter, system-ui, sans-serif; font-size: 1.1rem; line-height: 1.8; '
        'background-color: #0f172a; color: #f8fafc; padding: 20px; border-radius: 10px; border: 1.5px solid #334155;">'
    )
    html_parts.append('<p style="margin-bottom: 12px; font-weight: 600; color: #94a3b8;">Token Attribution Explanation:</p>')
    html_parts.append('<div style="display: flex; flex-wrap: wrap; gap: 6px; align-items: center;">')

    for word, weight in tokens_weights:
        abs_weight = min(1.0, abs(weight) * 2.5) # Scale intensity
        
        if weight > 0.02:
            # Bullying signal: Red / Pink
            bg_color = f"rgba(239, 68, 68, {max(0.25, abs_weight):.2f})"
            border_color = "#f87171"
            text_color = "#ffffff"
        elif weight < -0.02:
            # Non-bullying / Neutral signal: Green
            bg_color = f"rgba(34, 197, 94, {max(0.25, abs_weight):.2f})"
            border_color = "#4ade80"
            text_color = "#ffffff"
        else:
            # Neutral: Dark slate badge
            bg_color = "rgba(51, 65, 85, 0.5)"
            border_color = "#475569"
            text_color = "#cbd5e1"

        span_html = (
            f'<span title="Weight: {weight:+.4f}" style="'
            f'background-color: {bg_color}; '
            f'border: 1px solid {border_color}; '
            f'color: {text_color}; '
            f'padding: 3px 8px; border-radius: 6px; font-weight: 500; display: inline-block;">'
            f'{word}'
            f'</span>'
        )
        html_parts.append(span_html)

    html_parts.append('</div>')
    
    # Add Legend
    html_parts.append(
        '<div style="margin-top: 16px; font-size: 0.85rem; display: flex; gap: 15px; color: #94a3b8;">'
        '<span><span style="display:inline-block; width:12px; height:12px; background:#ef4444; border-radius:3px; margin-right:5px;"></span>Toward Cyberbullying</span>'
        '<span><span style="display:inline-block; width:12px; height:12px; background:#22c55e; border-radius:3px; margin-right:5px;"></span>Toward Non-Bullying</span>'
        '</div>'
    )
    html_parts.append('</div>')

    return "".join(html_parts)


_explainer_instance: Optional[TextExplainer] = None

def explain_text(text: str, model_dir: str = "models_saved/transformer") -> Tuple[List[Tuple[str, float]], str]:
    """End-to-end explanation generator returning token weights list and rendered HTML."""
    global _explainer_instance
    if _explainer_instance is None:
        _explainer_instance = TextExplainer(model_dir=model_dir)

    tokens_weights = _explainer_instance.explain_tokens_lime(text)
    html_markup = render_explanation_html(tokens_weights, text=text)
    return tokens_weights, html_markup

