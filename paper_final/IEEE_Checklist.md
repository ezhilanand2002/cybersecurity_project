# IEEE Conference & Reviewer Compliance Checklist (`paper_final/IEEE_Checklist.md`)

- [x] **Paper Format:** US Letter (`8.5 x 11.0` in), margins `0.75` top, `1.0` bottom, `0.625` left/right, two-column IEEE conference layout, Times New Roman `10 pt` body.
- [x] **Exact Page Count:** `8` pages (`PDF_PAGES=8` verified via Word COM PDF export).
- [x] **Abstract:** Single paragraph, `212` words (within `200–250` word requirement), followed by `Index Terms`.
- [x] **Conclusions and Future Work:** Combined single section (`VII`) formatted as one paragraph.
- [x] **Sequential Numbering & Citations:** Equations `(1)–(4)`, Tables `I–IX`, Figures `1–2`, and References `[1]–[34]` numbered strictly by order of first appearance; zero uncited references and zero broken citations.
- [x] **No File Names or Unresolved Placeholders in Paper Text:** Zero `.py`, `.csv`, `.json`, `.yaml`, `VALUE NEEDED`, or `NOT FOUND` tokens anywhere inside `Final_Paper.docx` / `Final_Paper.pdf`.
- [x] **Reproducible Leak-Free Evaluation:** Tuned strictly on `train_v2`/`val_v2`, evaluated once on frozen `test_v1` (`N=600`: `0.6650` Acc, `0.6472` Macro-F1, `0.8083` BinAcc) and `test_tanglish` (`N=300`: `0.5933` Acc, `0.5970` Macro-F1, `0.9200` High recall).
- [x] **Forensic Explanation of `97.5%`:** Documented root cause (binary `119`-token `sample.csv` prototype, pre-split TF-IDF leakage, static report-generator tables) cleanly in Discussion & Conclusion alongside genuine binary-collapsed comparison (`80.83%`).
- [x] **Live Application Integration:** Phase 5 4-class stack wired directly into `/predict`, `/predict/batch`, `explain.py`, and React `Cyberbullying Monitor` (`70/70` pytest tests passing, frontend bundle rebuilt, verified live via browser subagent).
- [ ] **Human Annotation Agreement (Blocked on External Annotators):** 200-sample dual-annotator kit created (`annotation/`), awaiting manual human labels (disclosed honestly as pending in Abstract, Section V-A, Section VI-D, Conclusions, `Response_to_Reviewers.docx`, and `OPEN_ITEMS.md`).
