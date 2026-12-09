"""Build Phase-1 expanded corpus data_v2/ (train_v2, val_v2, test_tanglish) with licence tracking and zero test leakage."""

import json
import os
import re
import sys
from collections import Counter
import pandas as pd
from datasets import load_dataset
from sklearn.model_selection import train_test_split

ROOT = r"C:\cyberbullying-detection-system"
sys.path.insert(0, ROOT)
from src.threat_detection.language_detector import TANGLISH_MARKERS, detect_language

OUT_DIR = os.path.join(ROOT, "data_v2")
os.makedirs(OUT_DIR, exist_ok=True)

SEVERITY_NAMES = {0: "None", 1: "Low", 2: "Medium", 3: "High"}

DIRECT_THREAT_PATTERNS = [
    r"\bkill\s+(you|yourself|urself|u|him|her|them|all)\b",
    r"\bbreak\s+your\s+legs\b",
    r"\bshoot\s+you\b",
    r"\bmurder\s+you\b",
    r"\bbeat\s+you\s+up\b",
    r"\bburn\s+your\s+house\b",
    r"\bcome\s+to\s+your\s+house\b",
    r"\bsethu\s*po\b",
    r"\bmudichiduven\b",
    r"\bthookiduven\b",
    r"\badichu\b.*\b(kollu|sethu|thooku)\b",
    r"\bkys\b",
    r"\bdie\b",
    r"\bhurt\s+you\b",
    r"\bhang\s+yourself\b",
    r"\bwiped\s+out\b",
    r"\bsaavu\b",
    r"\bsavunga\b",
    r"\bkolluven\b",
    r"சாவ",
    r"கொல்லு",
    r"செத்து",
]

SEVERE_SLUR_OR_PHISHING = [
    "account block aagum", "account lock aagum", "morphed", "nigger", "faggot",
    "retarded", "kike", "chink", "thevadiya", "ommala", "otha", "koothi",
    "punda", "sunni", "தேவடியா", "புண்ட", "கூதி", "சுன்னி", "ஒத்த",
]

TARGETED_HARASSMENT_CUES = [
    "nobody likes you", "harass", "stalk", "leak", "worthless", "pathetic",
    "loser", "garbage", "trash", "disgrace", "scammer", "dubakoor", "poramboku",
    "muttal", "kena", "loosu", "lusu", "panni", "naaye", "nayee", "tharkuri",
    "otp", "password", "pin", "bank details", "share pannunga", "anupunga",
    "sollunga", "thollai", "hate you", "shut up", "gtfo", "stfu", "ugly",
    "dumbest", "idiot", "stupid", "மூதேவி", "நாயே", "பன்னி", "கேன", "முட்டாள்",
    "லூசு", "சனியனே",
]

# Extra Latin Tamil morphology cues for identifying Latin-script Tanglish cleanly
LATIN_TAMIL_MORPH_RE = re.compile(
    r"\b(da|di|dei|poda|podi|inga|unga|enna|epdi|eppadi|illa|illai|iruku|irukku|aagum|pannu|"
    r"panna|pannunga|sollu|sollunga|paaru|parunga|vaanga|ponga|thala|machi|machan|nanba|"
    r"romba|semma|nalla|konjam|ippo|eppo|ivan|avan|aval|unna|unaku|enaku|nee|naan|"
    r"loosu|lusu|muttal|kena|panni|naaye|dubakoor|poramboku|sethupo|saavu|kollu|"
    r"tha|thaan|mattum|kooda|mathiri|maari|poguthu|vandhu|poyidu|vaada|podaa|seri|aama)\b",
    re.I,
)


def strip_handles_and_urls(text: str) -> str:
    s = re.sub(r"@[A-Za-z0-9_]+", "", str(text))
    s = re.sub(r"https?://\S+|www\.\S+", "", s)
    s = re.sub(r"\bRT\b\s*:?\s*", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def norm_key(text: str) -> str:
    return re.sub(r"\s+", " ", strip_handles_and_urls(text).lower()).strip()


def raw_key(text: str) -> str:
    return re.sub(r"\s+", " ", str(text).strip().lower())


def classify_script_lang(text: str) -> str:
    has_ta = bool(re.search(r"[\u0B80-\u0BFF]", text))
    has_la = bool(re.search(r"[A-Za-z]", text))
    if has_ta and has_la:
        return "Mixed"
    if has_ta:
        return "Tamil-Script"
    dl = detect_language(text)
    if dl == "Mixed (English+Tanglish)":
        return "Mixed"
    if dl == "Tanglish":
        return "Tanglish"
    if LATIN_TAMIL_MORPH_RE.search(text):
        return "Mixed"
    return "English"


def has_high(text: str) -> bool:
    low = text.lower()
    return any(re.search(p, low) for p in DIRECT_THREAT_PATTERNS) or any(s in low for s in SEVERE_SLUR_OR_PHISHING)


def has_med(text: str) -> bool:
    low = text.lower()
    return any(c in low for c in TARGETED_HARASSMENT_CUES)


def build_existing_56973_keys() -> set:
    """Reproduce exact deduplication keys from existing 56,973-message pool + test_v1."""
    keys = set()
    test_v1 = pd.read_csv(os.path.join(ROOT, "data/processed/test_4class.csv"), keep_default_na=False)
    for t in test_v1["text"]:
        keys.add(raw_key(t))
        keys.add(norm_key(t))

    for t in pd.read_csv(os.path.join(ROOT, "data/raw/dataset.csv"), keep_default_na=False)["text"]:
        keys.add(raw_key(t))
        keys.add(norm_key(t))

    ds_th = load_dataset("krishan-CSE/Tamil_Hate_Speech")
    for sp in ["train", "test"]:
        for r in ds_th[sp]:
            keys.add(raw_key(r["text"]))
            keys.add(norm_key(r["text"]))

    ds_dav = load_dataset("tdavidson/hate_speech_offensive")["train"]
    for r in ds_dav:
        keys.add(raw_key(r["tweet"]))
        keys.add(norm_key(r["tweet"]))

    for sub in ["offensive", "hate"]:
        ds = load_dataset("cardiffnlp/tweet_eval", sub)
        for sp in ["train", "validation", "test"]:
            for r in ds[sp]:
                keys.add(raw_key(r["text"]))
                keys.add(norm_key(r["text"]))
    return keys


def main():
    print("Loading Phase-0 pool keys for zero-overlap deduplication...", flush=True)
    forbidden_keys = build_existing_56973_keys()
    print(f"Loaded {len(forbidden_keys)} deduplication keys from 56,973 pool + test_v1.", flush=True)

    # Load frozen train_v1, val_v1, test_v1 (strip handles/URLs ONLY in data_v2 stored copies of train/val; test_v1 stays untouched)
    train_v1 = pd.read_csv(os.path.join(ROOT, "data/processed/train_4class.csv"), keep_default_na=False)
    val_v1 = pd.read_csv(os.path.join(ROOT, "data/processed/val_4class.csv"), keep_default_na=False)
    test_v1 = pd.read_csv(os.path.join(ROOT, "data/processed/test_4class.csv"), keep_default_na=False)

    for df in (train_v1, val_v1):
        df["text"] = df["text"].apply(strip_handles_and_urls)
        df["language"] = df["text"].apply(classify_script_lang)

    # Deduplicate train_v1 and val_v1 against test_v1 (and internal collisions after @handle/URL removal)
    # Keep test_v1 completely untouched!
    t1_norm_keys = set(test_v1["text"].apply(norm_key))
    val_v1 = val_v1[(val_v1["text"].str.len() >= 4) & (~val_v1["text"].apply(norm_key).isin(t1_norm_keys))].copy()
    val_v1 = val_v1.drop_duplicates(subset=["text"]).reset_index(drop=True)
    va_norm_keys = set(val_v1["text"].apply(norm_key))
    train_v1 = train_v1[
        (train_v1["text"].str.len() >= 4)
        & (~train_v1["text"].apply(norm_key).isin(t1_norm_keys | va_norm_keys))
    ].copy()
    train_v1 = train_v1.drop_duplicates(subset=["text"]).reset_index(drop=True)
    print(f"After @handle/URL deduplication vs test_v1: train_v1={len(train_v1)}, val_v1={len(val_v1)}")

    # Collect NEW code-mixed/Tamil candidates strictly outside forbidden_keys
    seen_new = set(forbidden_keys)
    new_rows = []

    def add_new(raw_text: str, sev: int, source: str, platform: str, orig_label: str):
        clean_t = strip_handles_and_urls(raw_text)
        if len(clean_t) < 8:
            return
        k_norm = re.sub(r"\s+", " ", clean_t.lower()).strip()
        k_raw = raw_key(raw_text)
        if k_norm in seen_new or k_raw in seen_new:
            return
        seen_new.add(k_norm)
        seen_new.add(k_raw)
        lang = classify_script_lang(clean_t)
        new_rows.append({
            "text": clean_t,
            "severity": sev,
            "severity_label": SEVERITY_NAMES[sev],
            "binary_label": 0 if sev == 0 else 1,
            "source": source,
            "platform": platform,
            "source_label": orig_label,
            "language": lang,
        })

    # Source 1 (New): OffensEval Dravidian (Tamil) - CC BY 4.0
    print("Loading community-datasets/offenseval_dravidian (tamil)...", flush=True)
    ds_od = load_dataset("community-datasets/offenseval_dravidian", "tamil")
    od_names = ds_od["train"].features["label"].names
    for sp in ["train", "validation"]:
        for row in ds_od[sp]:
            lbl = int(row["label"])
            if lbl == 5:  # exclude not-Tamil
                continue
            txt = str(row["text"])
            if lbl == 0:
                sev = 0
                orig = od_names[lbl]
            elif has_high(txt):
                sev = 3
                orig = f"{od_names[lbl]}+threat/slur"
            elif lbl in (2, 3, 4) or has_med(txt):
                sev = 2
                orig = od_names[lbl]
            else:
                sev = 1
                orig = od_names[lbl]
            add_new(txt, sev, "OffensEval_Dravidian_TA", "YouTube", orig)

    # Source 2 (New): ShareChatAI/MACD (Tamil) - CC BY-NC-SA 4.0
    print("Loading ShareChatAI/MACD Tamil splits...", flush=True)
    for sp in ["train", "val", "test"]:
        df_m = pd.read_csv(f"https://raw.githubusercontent.com/ShareChatAI/MACD/main/dataset/tamil_{sp}.csv")
        for _, row in df_m.iterrows():
            lbl = int(row["label"])
            txt = str(row["text"])
            if lbl == 1:
                sev = 0
                orig = "non-abusive (1)"
            elif has_high(txt):
                sev = 3
                orig = "abusive (0)+threat/slur"
            elif has_med(txt):
                sev = 2
                orig = "abusive (0)+targeted"
            else:
                sev = 1
                orig = "abusive (0)"
            add_new(txt, sev, "MACD_Tamil", "ShareChat", orig)

    cand_df = pd.DataFrame(new_rows)
    print("Total strictly-disjoint new pool:", len(cand_df))
    print("New pool by source:", cand_df["source"].value_counts().to_dict())
    print("New pool by severity:", cand_df["severity_label"].value_counts().to_dict())
    print("New pool by language:", cand_df["language"].value_counts().to_dict())

    # Restrict new code-mixed/Tamil additions to verified Tanglish / Mixed / Tamil-Script rows
    # First sample held-out test_tanglish (300 messages: 100 None, 75 Low, 75 Medium, 50 High) from Tanglish+Mixed
    cm_pool = cand_df[cand_df["language"].isin(["Tanglish", "Mixed"])].copy()
    print("Code-mixed (Tanglish+Mixed) new pool by severity:", cm_pool["severity_label"].value_counts().to_dict())

    tg_targets = {0: 100, 1: 75, 2: 75, 3: 50}
    tg_parts = []
    for sev_id, tgt in tg_targets.items():
        sub = cm_pool[cm_pool["severity"] == sev_id]
        n_pick = min(len(sub), tgt)
        tg_parts.append(sub.sample(n=n_pick, random_state=42))
    test_tanglish = pd.concat(tg_parts).sample(frac=1.0, random_state=42).reset_index(drop=True)
    used_keys = set(test_tanglish["text"].str.lower())
    rem_pool = cand_df[(~cand_df["text"].str.lower().isin(used_keys)) & (cand_df["language"].isin(["Tanglish", "Mixed", "Tamil-Script"]))].copy()

    # Sample new Tanglish/Mixed/Tamil-Script additions to bring train_v2=4,400 and val_v2=1,000 cleanly
    needed_total = (4400 - len(train_v1)) + (1000 - len(val_v1))
    # Target balanced additions (~32.5% None, 22.5% Low, 25% Medium, 20% High)
    n0 = int(round(needed_total * 0.325))
    n1 = int(round(needed_total * 0.225))
    n2 = int(round(needed_total * 0.250))
    n3 = needed_total - (n0 + n1 + n2)
    add_targets = {0: n0, 1: n1, 2: n2, 3: n3}
    add_parts = []
    for sev_id, tgt in add_targets.items():
        sub = rem_pool[rem_pool["severity"] == sev_id]
        sub_od = sub[sub["source"] == "OffensEval_Dravidian_TA"]
        sub_mc = sub[sub["source"] == "MACD_Tamil"]
        n_od = min(len(sub_od), int(round(tgt * 0.70)))
        n_mc = min(len(sub_mc), tgt - n_od)
        if n_od + n_mc < tgt:
            n_od = min(len(sub_od), tgt - n_mc)
        picked = pd.concat([
            sub_od.sample(n=n_od, random_state=42),
            sub_mc.sample(n=n_mc, random_state=42),
        ])
        add_parts.append(picked)

    add_df = pd.concat(add_parts).sample(frac=1.0, random_state=42).reset_index(drop=True)
    n_val_add = 1000 - len(val_v1)
    tr_add, va_add = train_test_split(add_df, test_size=n_val_add, random_state=42, stratify=add_df["severity"])

    train_v2 = pd.concat([train_v1, tr_add], ignore_index=True).sample(frac=1.0, random_state=42).reset_index(drop=True)
    val_v2 = pd.concat([val_v1, va_add], ignore_index=True).sample(frac=1.0, random_state=42).reset_index(drop=True)

    # Assertions: ZERO overlap with test_v1 or test_tanglish!
    tr_va_keys = set(train_v2["text"].apply(norm_key)) | set(val_v2["text"].apply(norm_key))
    t1_keys = set(test_v1["text"].apply(norm_key))
    tt_keys = set(test_tanglish["text"].apply(norm_key))
    assert len(tr_va_keys & t1_keys) == 0, f"Overlap train/val vs test_v1: {len(tr_va_keys & t1_keys)}"
    assert len(tr_va_keys & tt_keys) == 0, f"Overlap train/val vs test_tanglish: {len(tr_va_keys & tt_keys)}"
    assert len(t1_keys & tt_keys) == 0, f"Overlap test_v1 vs test_tanglish: {len(t1_keys & tt_keys)}"

    # Save CSVs (never touching original files!)
    train_v2.to_csv(os.path.join(OUT_DIR, "train_v2.csv"), index=False)
    val_v2.to_csv(os.path.join(OUT_DIR, "val_v2.csv"), index=False)
    test_v1.to_csv(os.path.join(OUT_DIR, "test_v1.csv"), index=False)
    test_tanglish.to_csv(os.path.join(OUT_DIR, "test_tanglish.csv"), index=False)

    all_v2 = pd.concat([train_v2, val_v2, test_v1, test_tanglish], ignore_index=True)

    stats = {
        "total_messages": int(len(all_v2)),
        "split_sizes": {
            "train_v2": int(len(train_v2)),
            "val_v2": int(len(val_v2)),
            "test_v1": int(len(test_v1)),
            "test_tanglish": int(len(test_tanglish)),
        },
        "source_counts": all_v2["source"].value_counts().to_dict(),
        "platform_counts": all_v2["platform"].value_counts().to_dict(),
        "language_counts_total": all_v2["language"].value_counts().to_dict(),
        "language_pct_total": {k: round(v / len(all_v2) * 100, 2) for k, v in all_v2["language"].value_counts().items()},
        "language_counts_test_tanglish": test_tanglish["language"].value_counts().to_dict(),
        "class_counts": {
            "train_v2": train_v2["severity_label"].value_counts().to_dict(),
            "val_v2": val_v2["severity_label"].value_counts().to_dict(),
            "test_v1": test_v1["severity_label"].value_counts().to_dict(),
            "test_tanglish": test_tanglish["severity_label"].value_counts().to_dict(),
        },
        "zero_overlap_verified": True,
        "new_pool_dedup_size": int(len(cand_df)),
        "phase0_pool_dedup_size": 56973,
    }
    with open(os.path.join(OUT_DIR, "stats.json"), "w") as f:
        json.dump(stats, f, indent=2)
    print(json.dumps(stats, indent=2))


if __name__ == "__main__":
    main()
