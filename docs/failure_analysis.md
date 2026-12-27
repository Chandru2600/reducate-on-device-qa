# Failure Analysis — Three Worst Observed Failures

The three failures below are taken directly from the real saved outputs in `evaluation/results/raw_baseline_dense.json` and `evaluation/results/raw_improved_hybrid.json`.

---

## Failure 1 — `U03` (Hybrid Run): Hallucinated Attendance Percentage Attributed to Wrong Page

- **Question:** *"What is the minimum attendance requirement percentage needed to appear for end-semester exams?"* (Unanswerable — `"attendance requirement"` appears **0 times** in the 359-page PDF.)
- **Assistant answered (Hybrid):** `"The minimum attendance requirement percentage needed to appear for end-semester exams is 40%. [Page 123]"`
- **Expected answer:** `ABSTAIN — "I could not find this in the document."`
- **Failure source:** **Generation + citation attribution** (secondary trigger: BM25/hybrid pulled page 123 into context with weak semantic similarity `0.436`, above the `0.25` threshold). Direct inspection confirmed **PDF Page 123 does not even contain the number `40`**.
- **Why this is severe:** In a real university setting, a fabricated exam-eligibility rule with a real-looking `[Page 123]` citation looks authoritative and could mislead students or staff.
- **Concrete next fix:**
  1. **Tighten the cosine similarity abstention threshold** (e.g., raise `min_similarity_score` from `0.25` to `0.50–0.55` after checking distribution: unanswerable queries scored `0.405–0.539`, whereas answerable queries scored `0.553–0.853`!).
  2. **Add a post-generation number/claim groundedness check**: reject or flag any generated percentage/number (like `40%`) that does not appear verbatim inside the cited page's chunk text.

---

## Failure 2 — `H08` (Both Runs; worst in Hybrid): Fabricated Textbooks & Authors

- **Question:** *"Which three textbooks are listed for 'Ethics and Legal Issues in AI' (ABAI2002L), and which PO does CO1 map to most strongly (value 3)?"*
- **Assistant answered (Hybrid):**
  > 1. *"The Ethics of Autonomous Systems" by John McDermott*
  > 2. *"Decision Making Under Uncertainty: A Practical Guide to Risk Analysis" by David J. Hand*
  > 3. *"The Ethical Implications of Data Collection and Usage in AI" by Michael J. Sandel*
  > *CO1 maps most strongly to PO1 [Page 71].*
  *(Baseline fabricated course codes `ABAI2108L, ABAI2109L, ABAI3118L` as textbook titles and also gave `PO1` instead of `PO8`.)*
- **Expected answer:** Page 72 lists (1) Vincent C. Müller, *Ethics of Artificial Intelligence* (Routledge, 2021); (2) Ryan Calo, A. Michael Froomkin, & Ian Kerr, *Robot Law* (Edward Elgar, 2016); (3) Cathy O'Neil, *Weapons of Math Destruction* (Crown, 2016). CO1 maps most strongly (`3`) to **`PO8`** (page 71).
- **Failure source:** **Retrieval (missed continuation Page 72) + Generation (severe hallucination instead of partial abstention)**.
- **Concrete next fix:**
  1. **Adjacent-page / parent-document context expansion:** Course syllabi routinely span 2–3 consecutive pages (`p71` = COs/PO matrix, `p72` = Textbooks). Retrieving `page_number + 1` (or grouping chunks by course code header) ensures Textbooks stay attached to the course header.
  2. **Require exact-quote verification** for book titles and author names, and prompt the model to state `"The textbooks were not in the retrieved excerpts"` rather than filling gaps from pretraining memory.

---

## Failure 3 — `H01` (Both Runs) & `H05` (Hybrid): Table Misread & Broken Arithmetic

- **Question (`H01`):** *"How does the 'Total Number of credits as Regulatory body' compare with the 'Total Number of credits as per curriculum' on the Summary of BTech AI Curriculum page, and which categories differ?"*
- **Assistant answered (Hybrid):** *"The 'Total Number of credits as Regulatory body' is 16, while the 'Total Number of credits as per curriculum' is 15. The categories that differ are BSC (Basic Sciences) and PCC (Project Concepts)."* *(No citation.)*
- **Expected answer:** Regulatory body total is **`165`** vs. curriculum total **`161`** (page 24). Differing categories: **BSC** (16 vs 15), **ESC** (8 vs 7), **PEC** (16 vs 18), **PROJ** (38 vs 36), **HSMC** (10 vs 8 [6+2]). *(Related example `H05` hybrid: retrieved the right pages and even read `38` correctly, but asserted `"combined total of 54 credits, which is less than ... 38 credits"` instead of `15 + 18 = 33 < 38`; baseline `H05` computed `"30 + 18 = 48 credits"`.)*
- **Failure source:** **Document extraction (flattened table layout) + Generation (1.5B reasoning/table-parsing limitation)**.
- **Concrete next fix:**
  1. **Table-aware PDF extraction (`pymupdf` `find_tables()` or `pdfplumber`):** Convert PDF tables into explicit **Markdown tables** with repeated column headers and row labels before chunking, instead of raw newline-flattened text where `16` and `15` detach from `BSC` and look like totals.
  2. **Test a stronger <4B model (`Qwen2.5-3B-Instruct` Q4_K_M, ~2.0 GB)** or add a lightweight Python calculator step for credit-summation queries.
