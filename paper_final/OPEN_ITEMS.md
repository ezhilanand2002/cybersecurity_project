# Open Items, Unverified Details & Disclosures (`paper_final/OPEN_ITEMS.md`)

1. **Human Annotation & Cohen's Kappa (`annotation/` — Pending Human Action):**
   - Created a 200-sample dual-annotator kit (`annotation/annotator_A.csv`, `annotation/annotator_B.csv`, `annotation/GUIDE.md`, `annotation/agreement.py`) stratified across `test_v1` (`133`) and `test_tanglish` (`67`).
   - Running `python annotation/agreement.py` confirms **`annotation not done`** because the human `label` columns are blank. Per Hard Rule 5, zero annotations were fabricated, Cohen's kappa is NOT claimed anywhere in `Final_Paper.pdf` or `Response_to_Reviewers.docx`, and all labels in `data_v2/` remain deterministically derived.

2. **CPU-Adapted Transformer Training Scope (Disclosed in Paper & `improve/REPORT.md`):**
   - Full 6-layer `distilbert-base-uncased` required `~19–22 min/epoch` on this CPU (`AMD Ryzen 3 3250U`, 2 physical / 4 logical cores, `5.9 GB` RAM, `cuda_available=False`), completing `3` epochs (`3,735.3 s`) at `lr=2e-5` (`0.5830` val acc / `0.5730` Macro-F1 -> promoted to `distilbert_best_v2`).
   - Secondary transformer runs (LR sweep `{2e-5, 3e-5, 5e-5}`, 3-seed `{42, 43, 44}`, `focal_loss`/`oversampling`, `distilbert-base-multilingual-cased`, and 5-fold CV OOF fold DistilBERT) froze embeddings + bottom 4 layers (`freeze4`, updating top-2 layers + head = `14.77M` params) to fit CPU time.
   - `distilbert_freeze4_oversampling` reflects its saved Epoch 2 checkpoint (`698.7 s`, `0.4197` val F1) after a server restart occurred during Epoch 3.
   - `xlm-roberta-base` (`31.90 s/step`, `~74.4 min/epoch` estimated) was benchmarked and excluded due to CPU infeasibility.

3. **URL Feature Meta-Weight on Privacy-Stripped Corpus:**
   - Per Rule 4, Twitter/social `@handles` and HTTP/WWW URLs were stripped from stored texts in `data_v2/` (`train_v2`, `val_v2`, `test_tanglish`) before training. Consequently, `URL_s` carried zero variance in `train_v2` and the learned meta-learner assigned `0.000` coefficient to `url_score_norm` (`learned_fusion_meta_v2.joblib`). Runtime API URL heuristics (`fuzzy_url.py` / `analyzer.py`) remain active on live unstripped inputs.

4. **Rule Engine & Label Derivation Overlap (Disclosed in Paper Limitations):**
   - Deterministic `Medium`/`High` mappings in `build_dataset.py` and `build_data_v2.py` (`DIRECT_THREAT_PATTERNS`, `TARGETED_HARASSMENT_CUES`, severe slurs) share patterns with the runtime rule engine, advantaging rule features.
   - Out of `50` highest-confidence `Low`/`Medium` errors audited on `val_v2` (`improve/label_audit.md`), `28` (`56%`) trace to coarse binary source-label / deterministic mapping ambiguity and `22` (`44%`) are model errors.

5. **Unmeasured Standalone Quantitative False-Positive Rate:**
   - Intent-filtering rules (playful/quote/informative offsets) are implemented and active, but an isolated false-positive reduction percentage on benign quote/news/security corpora was not separately measured; the claim in `Final_Paper.pdf` strictly reads `"designed to reduce false positives"`.

6. **Origin of Earlier Figures (`97.5%`, `0.974`, `48 ms`, `85 ms`) & Prior Phase-0 Submission (`61.17% / 65.67%`):**
   - For author awareness when reviewing `Response_to_Reviewers.docx` (not attributed without proof in the response letter): inspection of pre-existing workspace files (`report_content_chapters4_7.py` lines 29–51, `build_full_report.py` lines 962 & 981, `complete_report_generator.py` line 1184) found hardcoded static arrays/strings matching `1.42 ms`, `~1.44 ms`, `0.9680`, and the unbacked `97.5% / 0.974 / 48 ms / 85 ms` summary in the original submission PDF.
   - The intermediate revision (`4,000` messages, scalar hybrid `61.17%`, DistilBERT `65.67%`, CPU latency `124.40 ms / 2086.73 ms`) originated from `build_dataset.py` + `train_severity_pipeline.py` + `finish_4class_eval.py`. In the current final paper (`paper_final/`), all reported values originate strictly from the expanded `6,300`-message `data_v2/` splits and executed `improve/` scripts (`improve/final_metrics.json`).

7. **Remaining Literature Full-Text Caveat:**
   - All bibliography DOIs/titles/venues/volumes/pages `[1]–[34]` are verified via CrossRef/publisher/ACL Anthology/DataCite records. As noted previously, paywalled full-text PDF tables for four existing manuscript citations (`[9]`, `[14]`, `[15]`, `[18]`) were not opened to inspect sub-table accuracies beyond abstracts; existing manuscript figures for `[1]–[25]` were preserved unchanged.
