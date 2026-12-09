"""Demo script generating token-level explainability visualization for an example input sentence."""

import logging
import os
from src.explainability.explain import explain_text

logger = logging.getLogger(__name__)
if not logger.handlers:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s")


def run_demo() -> None:
    """Execute explainability demo on a target cyberbullying test sentence."""
    test_sentence = "You are a pathetic loser, shut the fuck up and kill yourself!"
    logger.info(f"Running explainability demo on test sentence:\n'{test_sentence}'")

    tokens_weights, html_markup = explain_text(test_sentence)

    output_dir = "notebooks/figures"
    os.makedirs(output_dir, exist_ok=True)
    output_file = os.path.join(output_dir, "explanation_example.html")

    with open(output_file, "w", encoding="utf-8") as f:
        f.write(html_markup)

    logger.info(f"Successfully saved HTML explanation visualization to {output_file}")
    logger.info("=== TOKEN ATTRIBUTION WEIGHTS SUMMARY ===")
    for word, weight in tokens_weights:
        print(f"Word: {word:<15} | Weight: {weight:+.4f}")


if __name__ == "__main__":
    run_demo()
