# Controlled Before-and-After Experiment: Dense vs. Hybrid Retrieval

## 1. Experiment Setup & Reproducibility

- **Controlled variable (ONLY change):** `retrieval_mode` changed from **`dense`** (FAISS cosine similarity) to **`hybrid`** (FAISS + BM25 fused via Reciprocal Rank Fusion, $k=60$).
- **Held constant:** PDF (`B.Tech-AI-Curriculum-AY-2024-28.pdf`, 359 pages, 1,177 chunks), `chunk_size=700`, `chunk_overlap=120`, `top_k=4`, embedding model (`sentence-transformers/all-MiniLM-L6-v2`), LLM (`Qwen2.5-1.5B-Instruct`, `Q4_K_M` GGUF, 1.54B params, Apache 2.0), `n_ctx=4096`, `n_threads=4`, `temperature=0.1`, `max_tokens=320`, `min_similarity_score=0.25`, system prompt, and all 25 evaluation questions.
- **Hardware / OS:** Linux 6.18.65 x86_64 (Ubuntu 24.04), 4 logical CPU cores (Intel Xeon @ 2.30GHz), 14.99 GiB RAM, CPU-only (`n_gpu_layers=0`).
- **Warm-up:** One warm-up query was executed before the timed 25-question loop in both runs (excluded from latency averages).
- **Memory measurement method:** Process Resident Set Size (RSS) recorded via `psutil.Process(os.getpid()).memory_info().rss` before model load, after model load, after retriever load, after warm-up, after each query, and peak across the run.
- **Revision note during grading:** PDF **Page 40** was found to contain a duplicate Semester-II table listing `ABAI1008L` (`4` credits), so `E04` expected supporting pages were revised from `[11]` to `[11, 40]` before scoring.

## 2. Before-and-After Results Table (Real Measured Outputs)

| Metric | Baseline (`dense`) | Improved (`hybrid` RRF) | Change |
|---|---:|---:|---:|
| Answer correctness — Easy (`/10`) | 4 / 10 (40.0%) | **6 / 10 (60.0%)** | +2 (+20.0 pp) |
| Answer correctness — Hard (`/10`) | 0 / 10 (0.0%) | 0 / 10 (0.0%) | 0 (0.0 pp) |
| **Answer correctness — Total (`/20`)** | **4 / 20 (20.0%)** | **6 / 20 (30.0%)** | **+2 (+10.0 pp)** |
| Expected-page hit rate (any expected page retrieved, `/20`) | 15 / 20 (75.0%) | **17 / 20 (85.0%)** | +2 (+10.0 pp) |
| Citation correctness (`/20`) | 5 / 20 (25.0%) | 5 / 20 (25.0%) | 0 (0.0 pp) |
| Unsupported claim / hallucination count (`/25`) | 7 / 25 (28.0%) | 7 / 25 (28.0%) | 0 (0.0 pp) |
| **Unanswerable abstention accuracy (`/5`)** | **5 / 5 (100.0%)** | **4 / 5 (80.0%)** | **−1 (−20.0 pp)** |
| Fabricated unretrieved page numbers caught by guard | 0 | 0 | 0 |
| Average retrieval time (s) | **0.034 s** | 0.622 s | +0.588 s |
| Average generation time (s) | **15.410 s** | 17.296 s | +1.886 s |
| **Average total response time (s)** | **15.444 s** | **17.918 s** | **+2.474 s** |
| Average query process RSS (MB)\* | 2,789.6 MB | 2,630.4 MB | −159.2 MB\* |
| Peak process RSS (MB)\* | 2,789.9 MB | 2,654.0 MB | −135.9 MB\* |

*\*Memory caveat:* The baseline run computed and saved the dense embedding matrix (`embeddings_cs700_ov120.npy`) inside the same Python process before querying, whereas the hybrid run loaded the cached `.npy` + `.index` files from disk. The 136 MB lower peak RSS therefore reflects **avoiding in-process embedding encoding**, not BM25 being lighter than dense-only search. Both runs comfortably fit inside 3 GB RSS on CPU.

## 3. Key Takeaways

1. **Where Hybrid RRF helped:** Recovering exact syllabus tables & course-code pages (`E02` retrieved page 10 and fixed `"3 years"` → `"4 years"`; `E04` recovered duplicate Sem-II table on page 40; `H04` retrieved page 11; `H05` retrieved page 10; `H07` retrieved page 60).
2. **Where the 1.5B SLM bottlenecked (Hard Qs stayed 0/10):** Even when the right pages were retrieved, `Qwen2.5-1.5B-Instruct (Q4_K_M)` struggled with flattened multi-column PDF tables (`H01`, `H04`, `H07`), basic arithmetic (`H05`: claimed `54 < 38`), omitted inline `[Page X]` citations, and returned over-terse page-only replies (`E08`, `H02`).
3. **Honest trade-off / regression:** On `U03` (unanswerable attendance question), dense abstained cleanly (`5/5` = 100%), while hybrid pulled in page 123 (higher lexical overlap) and the 1.5B model fabricated `"40%"` — dropping abstention to `4/5` (80%).
4. **Why both results matter:** Hybrid retrieval improved **recall (+10 pp)** and **easy-question accuracy (+20 pp)** at a modest +2.5 s CPU latency cost, showing that the next biggest gains must come from **table-aware chunking, prompt/output-format enforcement, numeric groundedness checks, and/or stepping up to a ~3B quantized model** rather than just tweaking vector search.

Full row-by-row sheets: [`evaluation/results/evaluation_sheet_combined.xlsx`](../evaluation/results/evaluation_sheet_combined.xlsx)
