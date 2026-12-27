# Controlled Before-and-After Experiment: Dense vs. Hybrid Retrieval

## 1. Experiment Setup & Reproducibility

- **Controlled variable (ONLY change):** `retrieval_mode` changed from **`dense`** (FAISS cosine similarity) to **`hybrid`** (FAISS + BM25 fused via Reciprocal Rank Fusion, $k=60$).
- **Held constant:** PDF (`B.Tech-AI-Curriculum-AY-2024-28.pdf`, 359 pages, 1,177 chunks), `chunk_size=700`, `chunk_overlap=120`, `top_k=4`, embedding model (`sentence-transformers/all-MiniLM-L6-v2`), LLM (`Qwen2.5-1.5B-Instruct`, `Q4_K_M` GGUF, 1.54B params, Apache 2.0), `n_ctx=4096`, `n_threads=4`, `temperature=0.1`, `max_tokens=320`, `min_similarity_score=0.25`, system prompt, and all 25 evaluation questions.
- **Hardware / OS:** Windows 11 (`10.0.26300`), 12th Gen Intel Core i5-12450H (`8` physical / `12` logical cores), `15.68` GB RAM, Python `3.12.10`, CPU-only (`n_gpu_layers=0`, `llama-cpp-python 0.3.19`).
- **Warm-up:** One warm-up query was executed before the timed 25-question loop in both runs (excluded from latency averages).
- **Memory measurement method:** Process Resident Set Size (RSS) recorded via `psutil.Process(os.getpid()).memory_info().rss` before model load (`116.4 MB`), after model load (`1,484.1 MB`), after retriever load, after warm-up, after each query, and peak across the run.
- **Revision note during grading:** PDF **Page 40** was found to contain a duplicate Semester-II table listing `ABAI1008L` (`4` credits), so `E04` expected supporting pages were revised from `[11]` to `[11, 40]` before scoring.
- **Supporting passages:** `evaluation/run_evaluation.py` saves `top_supporting_page`, `top_supporting_passage` (exact Rank 1 chunk text), and full `supporting_passages` per row in `evaluation/results/raw_*.json`; CSV and XLSX detail sheets include the Rank 1 passage text directly.

## 2. Before-and-After Results Table (Real Measured Outputs on Windows PC)

| Metric | Baseline (`dense`) | Improved (`hybrid` RRF) | Change |
|---|---:|---:|---:|
| Answer correctness — Easy (`/10`) | 4 / 10 (40.0%) | **5 / 10 (50.0%)** | +1 (+10.0 pp) |
| Answer correctness — Hard (`/10`) | 0 / 10 (0.0%) | 0 / 10 (0.0%) | 0 (0.0 pp) |
| **Answer correctness — Total (`/20`)** | **4 / 20 (20.0%)** | **5 / 20 (25.0%)** | **+1 (+5.0 pp)** |
| Expected-page hit rate (any expected page retrieved, `/20`) | 15 / 20 (75.0%) | **17 / 20 (85.0%)** | +2 (+10.0 pp) |
| Citation correctness (`/20`) | 5 / 20 (25.0%) | 5 / 20 (25.0%) | 0 (0.0 pp) |
| Unsupported claim / hallucination count (`/25`) | 7 / 25 (28.0%) | 7 / 25 (28.0%) | 0 (0.0 pp) |
| **Unanswerable abstention accuracy (`/5`)** | **5 / 5 (100.0%)** | **4 / 5 (80.0%)** | **−1 (−20.0 pp)** |
| Fabricated unretrieved page numbers caught by guard | 0 | 0 | 0 |
| Average retrieval time (s) | **0.019 s** | 0.385 s | +0.367 s |
| Average generation time (s) | **8.034 s** | 8.328 s | +0.294 s |
| **Average total response time (s)** | **8.053 s** | **8.713 s** | **+0.660 s** |
| Average query process RSS (MB)\* | 2,266.2 MB | 2,063.2 MB | −203.0 MB\* |
| Peak process RSS (MB)\* | 2,389.5 MB | 2,205.0 MB | −184.5 MB\* |

*\*Memory caveat:* Both runs loaded the prebuilt index (`data/index/embeddings_cs700_ov120.npy` and `faiss_cs700_ov120.index`) sequentially inside one Python process; the slightly lower RSS during Hybrid reflects Windows memory working-set reclamation and freeing the previous retriever before the second run. Both runs stayed under ~2.4 GB RSS on CPU.

## 3. Key Takeaways

1. **Where Hybrid RRF helped:** Recovering exact syllabus tables & course-code pages (`E02` retrieved page 10 and fixed `"3 years"` → `"4 years"`; `E04` recovered duplicate Sem-II table on page 40 with `ABAI1008L` — though strict rubric graded `0` because it omitted `4 credits`; `H04` retrieved page 11; `H05` retrieved page 10; `H07` retrieved page 60).
2. **Where the 1.5B SLM bottlenecked (Hard Qs stayed 0/10):** Even when the right pages were retrieved, `Qwen2.5-1.5B-Instruct (Q4_K_M)` struggled with flattened multi-column PDF tables (`H01`, `H04`, `H07`), basic arithmetic (`H05`: claimed `54 < 38` in Hybrid and `30 + 18 = 48` in Baseline), omitted inline `[Page X]` citations, and returned over-terse page-only replies (`E08`, `E10`, `H02`).
3. **Honest trade-off / regression:** On `U03` (unanswerable attendance question), dense abstained cleanly (`5/5` = 100%), while hybrid pulled in page 123 (higher lexical overlap) and the 1.5B model fabricated `"40%"` — dropping abstention to `4/5` (80%).
4. **Why both results matter:** Hybrid retrieval improved **expected-page recall (+10 pp)** and **easy-question accuracy (+10 pp)** at a modest `+0.66 s` CPU latency cost, showing that the next biggest gains must come from **table-aware chunking, prompt/output-format enforcement, numeric groundedness checks, and/or stepping up to a ~3B quantized model** rather than just tweaking vector search.

Full row-by-row sheets: [`evaluation/results/evaluation_sheet_combined.xlsx`](../evaluation/results/evaluation_sheet_combined.xlsx)
