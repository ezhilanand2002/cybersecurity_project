# Open Items & Integrity Disclosures (`paper_final/OPEN_ITEMS.md`)

1. **Human Annotation Kit Pending (`annotation/`):**
   - `annotation/annotator_A.csv` and `annotation/annotator_B.csv` (`200` stratified samples) contain blank human label columns; `python annotation/agreement.py` prints `annotation not done`. Independent expert Cohen's kappa cannot be reported until real annotators fill those files.

2. **Forensic Origin of Earlier `97.5%` / `0.974` / `48 ms` / `85 ms` Claim:**
   - **Legacy Binary Vectorizer (`models_saved/baseline/vectorizer.joblib`):** `119` vocabulary terms fit strictly on the `15`-row synthetic placeholder `data/raw/sample.csv`, yielding `100%` on `sample.csv` (`N=15`) but `47.67%` binary accuracy on real `test_v1` (`N=600`).
   - **Legacy Binary Transformer (`models_saved/transformer/`):** Configured with `2` classes (`num_labels=2`), scoring `46.67%` on `sample.csv` and `57.83%` (`Macro-F1 = 0.4122`) on `test_v1` binary.
   - **TF-IDF Leakage in `src/models/baseline.py`:** `vectorizer.fit_transform(X_raw)` executed prior to `train_test_split`, inflating test estimates slightly (`79.50%` vs `79.00%` binary LR; `63.17%` vs `62.50%` 4-class LR on `data/raw/dataset.csv`).
   - **Hardcoded Report Arrays (`report_content_chapters4_7.py` / `build_full_report.py` / `complete_report_generator.py`):** Contained static benchmark tables (`0.9210 / 0.9340 / 0.9180 / 0.9460 / 0.9680`, `1,161` support rows) not produced by any script. No checkpoint or script in the project achieves `97.5%` on leak-free 4-class splits (`80.83%` when Phase 5 is collapsed to binary `None` vs `Bullying`).

3. **Unresolved Dataset Mapping Ambiguity (`improve/label_audit.md`):**
   - `28/50` (`56%`) of top-confidence validation errors on `Low` / `Medium` stem from merging coarse binary offensive/hate datasets under heuristic severity rules, capping 4-class accuracy around `66–70%` without independent human re-annotation.

4. **Tanglish vs. URL Fuzzy-Matching Module Split:**
   - Normalized Levenshtein matching (`sim >= 0.75`, `Dlev <= 2`, `len >= 4`) in `src/threat_detection/fuzzy_url.py` is invoked for English credential tokens (`analyzer.py`) and lexicon coverage (`measure_tanglish.py`); Tanglish phrase rules use normalized substring matching, and stored `data_v2/` splits strip URLs for privacy (causing learned offline meta-weights near `0` on URL score while live URL risk analysis remains active in `analyzer.py` / `severity_inference.py`).

5. **CPU Hardware Constraint:**
   - All experiments ran on an AMD Ryzen 3 3250U (`2` physical / `4` logical cores, `5.92 GB` RAM, no GPU). Full `xlm-roberta-base` fine-tuning (`~74.4 min/epoch` estimated on CPU) remains deferred to GPU hardware.

6. **Remaining Manual Author Action Items:**
   - Complete human labelling in `annotation/annotator_A.csv` & `annotator_B.csv`, then run `python annotation/agreement.py` before final camera-ready upload if reviewer feedback requires observed Cohen's kappa.
   - Verify no residual institutional author affiliation edits are needed prior to ICIACS portal upload.
