# One-Page Submission Note: Tools, Time Spent & Week-One Plan

## 1. AI Tools & Open-Source Stack Used

| Tool / Component | Purpose in This Submission |
|---|---|
| **Qwen2.5-1.5B-Instruct (`Q4_K_M` GGUF)** | Local <4B open-source SLM (1.54B params, Apache 2.0) running inference fully on CPU via `llama-cpp-python` |
| **sentence-transformers (`all-MiniLM-L6-v2`)** | Local dense embedding model for PDF chunks and queries |
| **FAISS (`faiss-cpu`) & `rank-bm25`** | Local vector search and BM25 lexical search for the dense vs. hybrid RRF experiment |
| **PyMuPDF (`pymupdf`)** | Page-accurate digital text extraction over the 359-page B.Tech AI curriculum PDF |
| **Streamlit, Pandas, OpenPyXL, psutil, pytest** | Local **Curriculum Lens** UI (custom light editorial theme, zero telemetry), evaluation sheets, RSS memory measurement, and automated smoke tests |
| **AI Coding Assistant (Antigravity)** | Assisted with environment setup (including resolving the Windows CPU `llama-cpp-python==0.3.19` wheel compatibility issue), scaffolding modular Python files, redesigning the **Curriculum Lens** UI, verifying official source URLs, executing local tests/evals, and compiling documentation. All code, evaluation outputs, scores, and source links should be personally reviewed and verified by the applicant before submission. |

*(No paid inference APIs, cloud LLMs, or external document-upload services were used to run the assistant or its evaluation.)*

## 2. Actual Time Spent

I spent approximately **2 hours total** on this assignment.

## 3. What I Would Build in Week One If Selected

1. **Day 1–2 — Real User Corpus & Hard Golden Set:** Work with one pilot department or product team to ingest 3–5 representative internal documents (including scanned/table-heavy PDFs) and build a 40-question domain-verified test set with explicit abstention and table-extraction checks.
2. **Day 3 — Table-Aware Chunking & Reranking:** Replace raw character splitting with layout/table-preserving extraction (so syllabus/policy tables keep column headers with each row) and benchmark a compact local cross-encoder reranker (e.g., `ms-marco-MiniLM-L-6-v2` or `bge-reranker-base`) against our hybrid baseline.
3. **Day 4 — Stronger Citation Verification & Groundedness Checks:** Move beyond page-number validation to **span-level quote verification** (checking that cited facts/numbers actually appear in the retrieved passage text) so a small 1.5B–3B model cannot subtly alter numbers.
4. **Day 5 — Pilot Packaging & Honest Benchmark Report:** Package a one-command offline launcher (with authentication/HTTPS notes for shared campus servers) and share a concise latency/accuracy/memory report comparing 1.5B vs. 3B quantized SLMs on target hardware.

## 4. Applicant Pre-Submission Checklist

- [ ] Personally inspect `evaluation/results/` outputs and confirm every graded score & evaluator note matches the evidence.
- [ ] Spot-check key source URLs in `university_research/universities_scored.xlsx` (especially secondary-sourced rows like MAHE scale and MIT-WPU placement counts).
- [x] Added my approximate total time spent: 2 hours.
- [ ] Record the **3-minute demo/pitch video** using `pitch/video_script_3min.md`. Submit the video or its share link in the Google Drive submission folder; adding it to GitHub is optional.
- [ ] Record the **separate 1–2 minute applicant introduction video** required for all applicants and add it to the Google Drive submission folder.
- [ ] Note whether you want to document/pin `llama-cpp-python==0.3.19` for Windows x64 CPUs lacking AVX-512 (tested on Intel Core i5-12450H).
- [ ] Make sure you can explain chunking, RRF fusion, cosine similarity threshold, citation stripping, and failure modes live without notes.
