# System Architecture & Local Data Flow

```text
+-----------------------------------------------------------------------+
|                     LOCAL MACHINE / ON-PREM SERVER                    |
|                (No cloud inference, no external APIs)                 |
|                                                                       |
|  [data/B.Tech-AI-Curriculum-AY-2024-28.pdf (359 pages)]               |
|          |                                                            |
|          v  src/ingest.py (PyMuPDF, per-page chunking)                |
|  [data/index/chunks_cs700_ov120.json]  (1,177 chunks w/ page_number)  |
|          |                                                            |
|          v  src/retriever.py (all-MiniLM-L6-v2, CPU, local_files_only)|
|  [FAISS IndexFlatIP]   +   [BM25Okapi Keyword Index]                  |
|          \                      /                                     |
|           v  (Dense OR Hybrid RRF)                                    |
|     Top-K Passages (with exact PDF page numbers & scores)             |
|          |                                                            |
|          v  src/rag_pipeline.py                                       |
|     1. Weak-evidence guard (top cosine < 0.25 -> abstain immediately) |
|     2. Grounded prompt (answer ONLY from excerpts, cite [Page X])     |
|          |                                                            |
|          v  src/llm.py (llama-cpp-python, CPU, n_gpu_layers=0)        |
|  [models/qwen2.5-1.5b-instruct-q4_k_m.gguf]  (1.54B, Apache 2.0)      |
|          |                                                            |
|          v  Post-generation safeguards                                |
|     - Strip/flag fabricated [Page X] not in retrieved_pages           |
|     - Detect abstention phrases -> standardized abstention reply      |
|          |                                                            |
|          v                                                            |
|  [app/streamlit_app.py]  Answer + Cited Page(s) + Expandable Sources  |
+-----------------------------------------------------------------------+
```

## Key Design Decisions (Easy to Explain in an Interview)

1. **Per-page chunking (`src/ingest.py`)**: Each PDF page is chunked independently so every chunk maps to **exactly one** 1-indexed PDF page number. That eliminates ambiguous cross-page citation drift.
2. **Dense vs. Hybrid RRF retrieval (`src/retriever.py`)**: Course codes like `ABAI2005L` or `ASAI3052L` are hard for dense semantic embeddings alone (`all-MiniLM-L6-v2`). Adding BM25 lexical matching fused with Reciprocal Rank Fusion (RRF, $k=60$) helps exact identifiers surface reliably without altering embeddings or adding an API.
3. **Citation verification guard (`src/rag_pipeline.py`)**: Small 1.5B models occasionally invent plausible page numbers. After generation, a regex extracts every `[Page X]` citation and validates it against the actual `retrieved_pages` set. Unretrieved page numbers are flagged and excluded from verified citations.
4. **Two-stage abstention**:
   - *Pre-generation*: If top cosine similarity across retrieved chunks falls below `0.25`, the pipeline abstains immediately (0 generation time, zero hallucination risk).
   - *Prompt-level*: The system prompt instructs Qwen2.5-1.5B-Instruct to reply `"I could not find this in the document."` whenever excerpts do not explicitly support an answer.
5. **Local-only runtime flags**: Once downloaded, `local_files_only=True`, `HF_HUB_OFFLINE=1`, `TRANSFORMERS_OFFLINE=1`, and `HF_HUB_DISABLE_TELEMETRY=1` ensure no remote calls happen during Q&A.
