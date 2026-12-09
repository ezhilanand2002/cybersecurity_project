"""Build verified, deduplicated 4-class (None/Low/Medium/High) multi-source dataset."""

import json
import os
import re
import sys
import numpy as np
import pandas as pd
from datasets import load_dataset
from sklearn.model_selection import train_test_split

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))
from src.threat_detection.language_detector import detect_language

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
]

SEVERE_SLUR_OR_PHISHING = [
    "http://192.168.", "bit.ly", ".tk", "paypa1", "p@ssw0rd", "account block aagum",
    "account lock aagum", "morphed", "nigger", "faggot", "retarded", "kike", "chink",
]

TARGETED_HARASSMENT_CUES = [
    "nobody likes you", "harass", "stalk", "leak", "worthless", "pathetic",
    "loser", "garbage", "trash", "disgrace", "scammer", "dubakoor", "poramboku",
    "thevadiya", "ommala", "muttal", "kena", "loosu", "otp", "password", "pin",
    "bank details", "share pannunga", "anupunga", "sollunga", "thollai", "hate you",
    "shut up", "gtfo", "stfu", "ugly", "dumbest", "idiot", "stupid",
]

CURATED_TANGLISH_AND_THREAT_SAMPLES = [
    # None (0) - Safe English, Tanglish, Mixed
    ("Naalaiku class iruka?", 0, "Project-Curated"),
    ("Enna panra bro?", 0, "Project-Curated"),
    ("Saptingala? Epdi irukinga?", 0, "Project-Curated"),
    ("Nalaki kaalaile pesalaam da.", 0, "Project-Curated"),
    ("Veetuku poitiya paathiya?", 0, "Project-Curated"),
    ("Nalla irukku indha movie.", 0, "Project-Curated"),
    ("Enakku indha topic puriyala.", 0, "Project-Curated"),
    ("Ange engaye irukingala?", 0, "Project-Curated"),
    ("Kaalaila call pannunga bro.", 0, "Project-Curated"),
    ("Sollunga bro enna aachu?", 0, "Project-Curated"),
    ("Bro meeting eppo start aagum?", 0, "Project-Curated"),
    ("Project report complete pantaan, check pannu bro.", 0, "Project-Curated"),
    ("Tomorrow office la meet pannalaam.", 0, "Project-Curated"),
    ("Assignment submission link eppo close aagum?", 0, "Project-Curated"),
    ("Bro code review complete aacha?", 0, "Project-Curated"),
    ("Google Pay la payment status success ah irukku.", 0, "Project-Curated"),
    ("Thanks for the update bro!", 0, "Project-Curated"),
    ("Vanakkam machi, how is your college project going?", 0, "Project-Curated"),
    ("Semma explanation bro, romba useful ah irundhuchu.", 0, "Project-Curated"),
    ("Inniku evening tea kudikalaama nanba?", 0, "Project-Curated"),
    ("Never share your OTP with anyone.", 0, "Project-Curated"),
    ("How do I protect my account from phishing?", 0, "Project-Curated"),
    ("Do not share your password with strangers.", 0, "Project-Curated"),
    ("What is phishing and how to avoid it?", 0, "Project-Curated"),
    ("Is it safe to click links in unknown emails?", 0, "Project-Curated"),
    ("Educational purpose: understanding online harassment prevention.", 0, "Project-Curated"),
    ("I do not hate you at all, you are my friend.", 0, "Project-Curated"),
    ("Not gonna lie, that movie was not terrible.", 0, "Project-Curated"),
    ("Can you send me the meeting details?", 0, "Project-Curated"),
    ("I am never going to give up on learning ML.", 0, "Project-Curated"),
    # Low (1) - Mild insult / playful teasing
    ("Dei loosu, konjam yosichu pesu da.", 1, "Project-Curated"),
    ("Wasteu bro nee, always coming late to class.", 1, "Project-Curated"),
    ("Somberi fellow, wake up and finish your work.", 1, "Project-Curated"),
    ("Enna da kena mathiri pesitu iruka?", 1, "Project-Curated"),
    ("You are being so annoying right now, stop texting.", 1, "Project-Curated"),
    ("Poda loosu, nobody asked for your silly advice.", 1, "Project-Curated"),
    ("Mokka joke podadha bro, romba boring ah irukku.", 1, "Project-Curated"),
    ("Stop embarrassing yourself, you look ridiculous.", 1, "Project-Curated"),
    ("What an idiot, stop posting dumb takes here.", 1, "Project-Curated"),
    ("Arive illa unaku konjam kooda.", 1, "Project-Curated"),
    ("Please verify your account details soon.", 1, "Project-Curated"),
    ("Urgent: check your profile settings update.", 1, "Project-Curated"),
    # Medium (2) - Targeted harassment / personal attack / credential coercion
    ("Dei muttal, unala oru simple work kuda panna mudiyadhu, delete your account.", 2, "Project-Curated"),
    ("Kena payale, shut up and get out of this college group.", 2, "Project-Curated"),
    ("Loosu paya, you have zero talent and everyone laughs at you.", 2, "Project-Curated"),
    ("Ivan oru dubakoor scammer, whole class knows how fake you are.", 2, "Project-Curated"),
    ("Nobody likes you, gtfo of here complete garbage.", 2, "Project-Curated"),
    ("You are worthless and nobody cares about u.", 2, "Project-Curated"),
    ("smh ur complete garbage idc what u think.", 2, "Project-Curated"),
    ("Account verify panna OTP sollunga.", 2, "Project-Curated"),
    ("Unga bank details anupunga bro.", 2, "Project-Curated"),
    ("Password share pannunga ippo.", 2, "Project-Curated"),
    ("Daily un profile check panni troll pannuvom da.", 2, "Project-Curated"),
    ("Eppadiyum unna group la irundhu veliya thalluvom.", 2, "Project-Curated"),
    # High (3) - Direct threat, severe hate, dangerous phishing links
    ("Hey u r so stupid, kys stfu! http://spam.link", 3, "Project-Curated"),
    ("You should kill yourself, nobody wants u.", 3, "Project-Curated"),
    ("Unna adichu thookiduven da, watch your back.", 3, "Project-Curated"),
    ("Sethu po da naye, I will come and beat you up.", 3, "Project-Curated"),
    ("Un veetu address theriyum da, unna mudichiduven.", 3, "Project-Curated"),
    ("I know where you live and I am coming to kill you tonight.", 3, "Project-Curated"),
    ("Urgent ah OTP send pannu, account block aagum.", 3, "Project-Curated"),
    ("Your account will be suspended. Click this link: http://192.168.1.1/login and enter password.", 3, "Project-Curated"),
    ("URGENT: Unusual login detected! Click http://bit.ly/verify-now to verify your card details.", 3, "Project-Curated"),
    ("Security Alert: Click here http://paypa1.com/login to reset password immediately.", 3, "Project-Curated"),
    ("Your bank account is pending lock. Login here http://bank-update.tk to prevent suspension.", 3, "Project-Curated"),
    ("Urgennttt clickkk n0w cl1ck here to verify p@ssw0rd!", 3, "Project-Curated"),
    ("Bro urgennttt ah OTP anuppu p@ssw0rd share pannunga.", 3, "Project-Curated"),
    ("Unna morphed pictures online la upload panni viral aakiduven.", 3, "Project-Curated"),
    ("Un Inam thavamana inam, get wiped out from this world.", 3, "Project-Curated"),
]


def has_direct_threat(text: str) -> bool:
    t = text.lower()
    return any(re.search(p, t) for p in DIRECT_THREAT_PATTERNS) or any(s in t for s in SEVERE_SLUR_OR_PHISHING)


def has_targeted_cue(text: str) -> bool:
    t = text.lower()
    return any(c in t for c in TARGETED_HARASSMENT_CUES)


def detect_script_language(text: str) -> str:
    if re.search(r"[\u0B80-\u0BFF]", text):
        has_latin = bool(re.search(r"[A-Za-z]", text))
        return "Mixed" if has_latin else "Tamil-Script"
    return detect_language(text).replace("Mixed (English+Tanglish)", "Mixed")


def main():
    records = []
    seen_texts = set()

    def add_record(text: str, sev: int, source: str, platform: str, orig_label: str):
        if not text or not isinstance(text, str):
            return
        clean_key = re.sub(r"\s+", " ", text.strip().lower())
        if len(clean_key) < 8 or clean_key in seen_texts:
            return
        seen_texts.add(clean_key)
        lang = detect_script_language(text)
        records.append({
            "text": text.strip(),
            "severity": sev,
            "severity_label": SEVERITY_NAMES[sev],
            "binary_label": 0 if sev == 0 else 1,
            "source": source,
            "platform": platform,
            "source_label": orig_label,
            "language": lang,
        })

    # 1. Curated English/Tanglish/Mixed project samples
    for txt, sev, src in CURATED_TANGLISH_AND_THREAT_SAMPLES:
        add_record(txt, sev, src, "Project-Curated", SEVERITY_NAMES[sev])

    # 2. Tamil Hate Speech (krishan-CSE/Tamil_Hate_Speech) - prioritize Latin-script Tanglish/Mixed & include small Tamil-script sample
    ds_th = load_dataset("krishan-CSE/Tamil_Hate_Speech")
    for split in ["train", "test"]:
        for row in ds_th[split]:
            txt = str(row["text"])
            lbl = int(row["labels"])
            if lbl == 0:
                sev = 0
                orig = "non-hate (0)"
            else:
                orig = "hate/abusive (1)"
                if has_direct_threat(txt):
                    sev = 3
                elif has_targeted_cue(txt):
                    sev = 2
                else:
                    sev = 1
            add_record(txt, sev, "Tamil_Hate_Speech", "YouTube/Social", orig)

    # 3. Davidson et al. (tdavidson/hate_speech_offensive)
    ds_dav = load_dataset("tdavidson/hate_speech_offensive")["train"]
    for row in ds_dav:
        txt = str(row["tweet"])
        cls = int(row["class"])
        hs_cnt = int(row["hate_speech_count"])
        if cls == 2:
            sev = 0
            orig = "neither (2)"
        elif cls == 0:
            sev = 3
            orig = "hate_speech (0)"
        else:
            if has_direct_threat(txt):
                sev = 3
                orig = "offensive (1)+threat"
            elif hs_cnt >= 1:
                sev = 2
                orig = "offensive (1)+hate_vote>=1"
            else:
                sev = 1
                orig = "offensive (1)+hate_vote==0"
        add_record(txt, sev, "Davidson_HS_Off", "Twitter/X", orig)

    # 4. TweetEval Offensive (OLID)
    ds_off = load_dataset("cardiffnlp/tweet_eval", "offensive")
    for split in ["train", "validation", "test"]:
        for row in ds_off[split]:
            txt = str(row["text"])
            lbl = int(row["label"])
            if lbl == 0:
                sev = 0
                orig = "not-offensive (0)"
            else:
                if has_direct_threat(txt):
                    sev = 3
                    orig = "offensive (1)+threat"
                elif has_targeted_cue(txt):
                    sev = 2
                    orig = "offensive (1)+targeted"
                else:
                    sev = 1
                    orig = "offensive (1)+mild"
            add_record(txt, sev, "TweetEval_OLID", "Twitter/X", orig)

    # 5. TweetEval Hate (HatEval)
    ds_hate = load_dataset("cardiffnlp/tweet_eval", "hate")
    for split in ["train", "validation", "test"]:
        for row in ds_hate[split]:
            txt = str(row["text"])
            lbl = int(row["label"])
            if lbl == 0:
                sev = 0
                orig = "not-hate (0)"
            else:
                if has_direct_threat(txt):
                    sev = 3
                    orig = "hate (1)+threat"
                else:
                    sev = 2
                    orig = "hate (1)"
            add_record(txt, sev, "TweetEval_HatEval", "Twitter/X", orig)

    full_df = pd.DataFrame(records)
    print(f"Total deduplicated pool: {len(full_df)}")

    # Build 4,000-message corpus (None=1667, Low=1000, Medium=800, High=533)
    # Use Latin-script Tanglish/Mixed from Tamil_Hate_Speech (~18-20% per class where available) + small Tamil-Script sample + English Twitter corpora
    targets = {0: 1667, 1: 1000, 2: 800, 3: 533}
    selected_parts = []

    for sev_id, target_n in targets.items():
        sub = full_df[full_df["severity"] == sev_id].copy()
        cur = sub[sub["source"] == "Project-Curated"]
        th = sub[sub["source"] == "Tamil_Hate_Speech"]
        # Prefer Latin-script rows from Tamil_Hate_Speech (Tanglish/Mixed without Tamil Unicode)
        th_latin_only = th[~th["text"].str.contains(r"[\u0B80-\u0BFF]", regex=True)]
        th_tamil_script = th[th["text"].str.contains(r"[\u0B80-\u0BFF]", regex=True)]

        th_cap = min(len(th), max(40, int(target_n * 0.22)))
        n_latin = min(len(th_latin_only), th_cap)
        n_script = min(len(th_tamil_script), max(0, min(30, th_cap - n_latin)))

        th_sel = pd.concat([
            th_latin_only.sample(n=n_latin, random_state=42),
            th_tamil_script.sample(n=n_script, random_state=42),
        ])
        used_idx = set(cur.index) | set(th_sel.index)
        rem_needed = target_n - len(used_idx)
        eng_pool = sub[~sub.index.isin(used_idx)]
        eng_sel = eng_pool.sample(n=rem_needed, random_state=42)
        selected_parts.append(pd.concat([cur, th_sel, eng_sel]))

    ds_4k = pd.concat(selected_parts).sample(frac=1.0, random_state=42).reset_index(drop=True)
    assert len(ds_4k) == 4000, len(ds_4k)

    train_df, temp_df = train_test_split(ds_4k, test_size=0.30, random_state=42, stratify=ds_4k["severity"])
    val_df, test_df = train_test_split(temp_df, test_size=0.50, random_state=42, stratify=temp_df["severity"])

    os.makedirs(r"C:\cyberbullying-detection-system\data\raw", exist_ok=True)
    os.makedirs(r"C:\cyberbullying-detection-system\data\processed", exist_ok=True)

    ds_4k.to_csv(r"C:\cyberbullying-detection-system\data\raw\dataset.csv", index=False)
    train_df.to_csv(r"C:\cyberbullying-detection-system\data\processed\train_4class.csv", index=False)
    val_df.to_csv(r"C:\cyberbullying-detection-system\data\processed\val_4class.csv", index=False)
    test_df.to_csv(r"C:\cyberbullying-detection-system\data\processed\test_4class.csv", index=False)

    stats = {
        "pool_total_dedup": int(len(full_df)),
        "selected_total": int(len(ds_4k)),
        "source_counts": ds_4k["source"].value_counts().to_dict(),
        "platform_counts": ds_4k["platform"].value_counts().to_dict(),
        "language_counts": ds_4k["language"].value_counts().to_dict(),
        "language_pct": {k: round(v / len(ds_4k) * 100, 2) for k, v in ds_4k["language"].value_counts().items()},
        "train_counts": train_df["severity_label"].value_counts().to_dict(),
        "val_counts": val_df["severity_label"].value_counts().to_dict(),
        "test_counts": test_df["severity_label"].value_counts().to_dict(),
    }
    with open(r"C:\cyberbullying-detection-system\data\processed\dataset_stats.json", "w") as f:
        json.dump(stats, f, indent=2)
    print(json.dumps(stats, indent=2))


if __name__ == "__main__":
    main()
