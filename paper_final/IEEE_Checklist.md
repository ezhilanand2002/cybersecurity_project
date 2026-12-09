# IEEE & Reviewer Verification Checklist (`paper_final/IEEE_Checklist.md`)

## A. IEEE Conference Format & Integrity Checks

| Check | Status | Verification Evidence |
|---|---|---|
| Page layout & length: US Letter (`8.5" x 11"`), 2 cols (`3.5"`), Times New Roman `10 pt`, margins `0.75"` top / `1.0"` bottom / `0.625"` sides, exact **8 pages** | **PASS** | `audit_paper_v2.py`: `Margins 0.75 1.0 0.625 0.625`, `Page size 8.5 x 11.0`, Word COM export `PDF_PAGES=8` |
| Abstract is ONE paragraph (`200–250` words) followed by `Index Terms` | **PASS** | Single paragraph, exact word count = `218` words |
| Roman-numeral sections (`I.–VII.`), lettered subsections (`A.–E.`), single cohesive `VII. Conclusions & Future Work` paragraph | **PASS** | Verified in visual PDF read (`pages 1–8`) |
| Every Table (`I–IX`), Figure (`1–2`), Equation (`(1)–(4)`), and Reference (`[1]–[34]`) cited sequentially and verified | **PASS** | `audit_paper_v2.py`: `Table ['I'..'IX']`, `Fig ['1','2']`, `Eq ['1'..'4']`, `0` uncited, `0` missing |
| Zero code filenames (`.py`, `.json`, `.csv`, etc.), placeholders (`VALUE NEEDED`), highlights, or fabricated numbers | **PASS** | `audit_paper_v2.py`: `Forbidden regex hits: []`; every number matches `final_metrics.json`, `final_config.json`, `stats.json`, `experiments.csv`, `distilbert_stats.json` |
| Freeze/leakage checks: `test_v1` (`N=600`) & `test_tanglish` (`N=300`) evaluated ONCE after freezing `final_config.json`; zero train/test text overlap | **PASS** | `data_v2/stats.json`: `zero_overlap_verified=true`; `final_config.json` timestamps precede `run_phase4_eval.py` |
| Metric, count, and latency invariants (`Phase 4.5`) | **PASS** | Splits `4400+1000+600+300 = 6300`; Sources `1622+1561+846+823+696+683+69 = 6300`; Component latency `0.40+1.58+8.22+121.10+8.55 = 139.85 ms = 139.85 ms` total |

---

## B. Reviewer Comment Status (`R1.1–R2.6`)

| Comment | Evidence Status | Notes |
|---|---|---|
| **R1.1** (Evaluation scope, override, URL role) | **Complete** | Standalone vs. Final Learned Fusion separated in `Table VII`, `Sec. V-B`, `Sec. VI-A`; override equality (`0.6350`/`0.5533`) & `URL_s=0.000` on URL-stripped data explicitly disclosed |
| **R1.2** (API vs. LIME latency separation) | **Complete** | `139.85 ms` API mean (`231.48 ms` p95) cleanly separated from post-prediction `1830.20 ms` LIME across Abstract, Sec. III-A, V-B, VI-C, Table IX, VII |
| **R1.3** (Total dataset & source counts) | **Complete** | `6,300`-message total (`4,400/1,000/600/300`) & all `7` sources tabulated in `Table V` & `Sec. V-A` |
| **R1.4 / R1.5** (LSTM figures & Table I citations) | **Complete** | `[2]` & `[7]` separated, `[8]` distinct, 'Ours' updated to new test results, `[1]–[34]` DOI-verified |
| **R2.1** (Datasets, platforms, train class counts, language %) | **Complete** | `Table V` & `Sec. V-A` include verified names, licences, platforms, train/val/test class breakdowns, and language shares (`56.59% / 27.87% / 15.46% / 0.08%`) |
| **R2.2** (Severity mapping & IAA / Cohen's kappa) | **INCOMPLETE (Pending Human Labelling)** | Deterministic per-dataset mapping (`Table VI`) and 50-error `label_audit.md` (`28` ambiguities / `22` model errors) added, plus 200-sample dual-annotator kit (`annotation/`); however `agreement.py` reports **`annotation not done`** so human kappa cannot yet be reported |
| **R2.3** (Tanglish normalisation & fuzzy params) | **Complete** | Re-measured `Table II` (`9` leet, `47` norm, `40` slang, `97` markers, `59 EN / 20 TA` phrases, `19.03%` Tanglish lexicon / `99.55%` subword-BiLSTM coverage, `sim >= 0.75`, `Dlev <= 2`, `len >= 4`, 14-word guard, tie-rank) |
| **R2.4** (Score scaling, weights, thresholds / learned fusion) | **Complete** | `Eq. (3)–(4)`, legacy Dirichlet weights vs. 5-fold OOF Multinomial LR coefficients (`14` features), `126` tuning trials, `tau_H=0.30` & `Table IV` documented cleanly |
| **R2.5** (BiLSTM & DistilBERT params & hardware) | **Complete** | Merged `Table III` & `Sec. IV-B` / `V-C` give exact BiLSTM (`oversampling`, `5,365` vocab, `15` ep) & DistilBERT (`full6`, `lr=2e-5`, `3` ep, CPU sweeps & `mDistilBERT`), real `AMD Ryzen 3 3250U` hardware |
| **R2.6** (Single-para Abstract, single Conclusions, clean English) | **Complete** | 218-word Abstract, 1-para `Sec. VII`, crisp technical English |
