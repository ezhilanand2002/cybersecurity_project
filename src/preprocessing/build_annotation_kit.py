"""Build Phase-2 human annotation kit (annotation/) with 200 stratified samples from test_tanglish and test_v1 (seed 42).
Never fills annotator labels; strips @handles and URLs from displayed annotation texts."""

import os
import re
import pandas as pd

ROOT = r"C:\cyberbullying-detection-system"
DATA_V2 = os.path.join(ROOT, "data_v2")
ANN_DIR = os.path.join(ROOT, "annotation")
os.makedirs(ANN_DIR, exist_ok=True)


def strip_pii(text: str) -> str:
    s = re.sub(r"@[A-Za-z0-9_]+", "", str(text))
    s = re.sub(r"https?://\S+|www\.\S+", "", s)
    s = re.sub(r"\bRT\b\s*:?\s*", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def main():
    t1 = pd.read_csv(os.path.join(DATA_V2, "test_v1.csv"), keep_default_na=False)
    t1["source_split"] = "test_v1"
    tt = pd.read_csv(os.path.join(DATA_V2, "test_tanglish.csv"), keep_default_na=False)
    tt["source_split"] = "test_tanglish"

    combined = pd.concat([t1, tt], ignore_index=True)
    combined["clean_annot_text"] = combined["text"].apply(strip_pii)
    combined = combined[combined["clean_annot_text"].str.len() >= 4].reset_index(drop=True)

    # Stratified sample of 200 messages across (source_split, severity_label, is_codemixed)
    combined["is_cm"] = (combined["language"] != "English").astype(str)
    combined["strat_group"] = combined["source_split"] + "|" + combined["severity_label"] + "|" + combined["is_cm"]
    vc = combined["strat_group"].value_counts()
    rare_keys = set(vc[vc < 4].index)
    # Only merge small rare_keys cleanly with sibling severity_label inside same source_split if needed
    combined["strat_group"] = combined.apply(
        lambda r: f"{r['source_split']}|{r['severity_label']}|ALL" if r["strat_group"] in rare_keys else r["strat_group"],
        axis=1,
    )
    vc2 = combined["strat_group"].value_counts()
    if (vc2 < 2).any():
        combined["strat_group"] = combined["source_split"] + "|" + combined["severity_label"]

    from sklearn.model_selection import train_test_split
    sample_df, _ = train_test_split(combined, train_size=200, random_state=42, stratify=combined["strat_group"])
    sample_df = sample_df.sample(frac=1.0, random_state=42).reset_index(drop=True)
    sample_df["id"] = [f"ANN_{i+1:03d}" for i in range(len(sample_df))]

    # Create UNFILLED annotator CSVs (id, text, label, notes) - DO NOT FILL LABELS!
    blank = pd.DataFrame({
        "id": sample_df["id"],
        "text": sample_df["clean_annot_text"],
        "label": "",
        "notes": "",
    })
    blank.to_csv(os.path.join(ANN_DIR, "annotator_A.csv"), index=False)
    blank.to_csv(os.path.join(ANN_DIR, "annotator_B.csv"), index=False)

    # Save reference proxy labels separately for agreement.py comparison
    ref = pd.DataFrame({
        "id": sample_df["id"],
        "source_split": sample_df["source_split"],
        "language": sample_df["language"],
        "rule_label": sample_df["severity_label"],
    })
    ref.to_csv(os.path.join(ANN_DIR, "reference_rule_labels.csv"), index=False)

    # Sample 3 non-test examples per class from train_v2 for GUIDE.md
    tr = pd.read_csv(os.path.join(DATA_V2, "train_v2.csv"), keep_default_na=False)
    guide_examples = {}
    for cls_name in ["None", "Low", "Medium", "High"]:
        sub = tr[tr["severity_label"] == cls_name]
        # pick readable mixed/English examples deterministically
        picks = sub.sample(n=min(3, len(sub)), random_state=42)["text"].apply(strip_pii).tolist()
        guide_examples[cls_name] = picks

    guide_lines = [
        "# Human Severity Annotation Guide (`annotation/`)",
        "",
        "Please label every row in your assigned CSV (`annotator_A.csv` or `annotator_B.csv`) independently, without consulting other annotators or reference labels.",
        "Enter **exact spelling** in the `label` column: `None`, `Low`, `Medium`, or `High`. Use `notes` for sarcasm, ambiguous code-mixing, or uncertainty.",
        "",
        "## Severity Class Definitions",
        "",
        "| Label | Definition | Moderation Criterion |",
        "|---|---|---|",
        "| **None** | Neutral, conversational, positive, or educational/quoting discussion of safety without targeting or attacking anyone. | No action required |",
        "| **Low** | Mild profanity, teasing, playful banter, or untargeted rudeness lacking repeated personal coercion or physical threats. | Monitor |",
        "| **Medium** | Targeted personal insults, persistent/identity-based harassment, slurs directed at an individual or group, or manipulative coercion without explicit violence. | Short-term review |",
        "| **High** | Explicit threats of violence or self-harm, extreme hate speech/severe slurs, blackmail, doxxing, or credential/financial extortion attempts. | Immediate review |",
        "",
        "## Training Examples (3 per class, handles/URLs stripped)",
        "",
    ]
    for cls_name in ["None", "Low", "Medium", "High"]:
        guide_lines.append(f"### `{cls_name}`")
        for idx, ex in enumerate(guide_examples[cls_name], 1):
            clean_ex = ex.replace("\n", " ").replace("`", "'")
            guide_lines.append(f"{idx}. `{clean_ex[:160]}`")
        guide_lines.append("")

    with open(os.path.join(ANN_DIR, "GUIDE.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(guide_lines))

    print(f"Created annotation kit: 200 items stratified across splits={sample_df['source_split'].value_counts().to_dict()}, labels={sample_df['severity_label'].value_counts().to_dict()}, languages={sample_df['language'].value_counts().to_dict()}")


if __name__ == "__main__":
    main()
