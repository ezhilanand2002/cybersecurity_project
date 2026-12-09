"""Compute Cohen's kappa (overall & per-class), inter-annotator confusion matrix, and annotator vs rule agreement."""

import os
import sys
import numpy as np
import pandas as pd
from sklearn.metrics import cohen_kappa_score, confusion_matrix

ANN_DIR = os.path.dirname(os.path.abspath(__file__))
CLASSES = ["None", "Low", "Medium", "High"]


def main():
    path_a = os.path.join(ANN_DIR, "annotator_A.csv")
    path_b = os.path.join(ANN_DIR, "annotator_B.csv")
    path_ref = os.path.join(ANN_DIR, "reference_rule_labels.csv")

    if not os.path.exists(path_a) or not os.path.exists(path_b):
        print("annotation not done")
        return

    df_a = pd.read_csv(path_a, keep_default_na=False)
    df_b = pd.read_csv(path_b, keep_default_na=False)

    labels_a = [str(x).strip() for x in df_a["label"]]
    labels_b = [str(x).strip() for x in df_b["label"]]

    if any(x == "" for x in labels_a) or any(x == "" for x in labels_b):
        print("annotation not done")
        return

    invalid_a = set(labels_a) - set(CLASSES)
    invalid_b = set(labels_b) - set(CLASSES)
    if invalid_a or invalid_b:
        print(f"Invalid labels detected: A={invalid_a}, B={invalid_b}. Expected {CLASSES}.")
        return

    overall_kappa = cohen_kappa_score(labels_a, labels_b, labels=CLASSES)
    cm = confusion_matrix(labels_a, labels_b, labels=CLASSES)
    print(f"Overall Cohen's kappa (N={len(labels_a)}): {overall_kappa:.4f}")
    print("\nPer-class One-vs-Rest Cohen's kappa:")
    for cls in CLASSES:
        bin_a = [1 if x == cls else 0 for x in labels_a]
        bin_b = [1 if x == cls else 0 for x in labels_b]
        print(f"  {cls:8s}: {cohen_kappa_score(bin_a, bin_b):.4f}")

    print("\nInter-annotator Confusion Matrix (rows=Annotator A, cols=Annotator B, order=None/Low/Medium/High):")
    print(pd.DataFrame(cm, index=CLASSES, columns=CLASSES))

    if os.path.exists(path_ref):
        df_ref = pd.read_csv(path_ref, keep_default_na=False)
        ref_lbl = [str(x).strip() for x in df_ref["rule_label"]]
        acc_a = np.mean([x == y for x, y in zip(labels_a, ref_lbl)])
        acc_b = np.mean([x == y for x, y in zip(labels_b, ref_lbl)])
        k_a = cohen_kappa_score(labels_a, ref_lbl, labels=CLASSES)
        k_b = cohen_kappa_score(labels_b, ref_lbl, labels=CLASSES)
        print(f"\nAgreement with rule-based labels -> Annotator A: acc={acc_a:.4f}, kappa={k_a:.4f} | Annotator B: acc={acc_b:.4f}, kappa={k_b:.4f}")


if __name__ == "__main__":
    main()
