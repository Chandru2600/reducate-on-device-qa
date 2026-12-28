# On-Device Document Q&A Assistant — Reducate.ai / Planto.ai Intern Assignment

A working, **100% local**, open-source retrieval-augmented generation (RAG) document Q&A assistant over a public **359-page B.Tech in Artificial Intelligence curriculum PDF** — paired with an honest 25-question before/after evaluation, failure analysis, a verified public-data scoring sheet of **25 private universities in India**, and pitch/submission materials.

- **Zero paid APIs, zero cloud inference, zero document uploads.**
- Runs fully offline on CPU once dependencies and model weights are downloaded.
- Every answer displays **validated PDF page citations** and **expandable source passages** so a reviewer can verify claims directly.

---

## Quick Demo Description

In the Streamlit web app (`app/streamlit_app.py`):
1. Enter a question about the 359-page curriculum PDF (or click a sample prompt).
2. A live **`Searching this document...`** status runs local `hybrid` (FAISS + BM25 RRF) or `dense` (FAISS) retrieval across **1,177 page-tagged chunks**.
3. The app displays:
   - The concise local-model answer (or **`I could not find this in the document.`** when evidence is missing)
   - Validated **Cited Page(s)**, **Retrieved Page(s)**, **Top Cosine Similarity**, and **Response Time**
   - **Expandable Supporting Source Passages** showing the exact chunk text and PDF page number

*(The required demo and introduction videos are recorded separately by the applicant and submitted in the Google Drive folder.)*

---

## Model & Document Used

### Local Open-Source Language Model (< 4B Parameters)
- **Model:** `Qwen2.5-1.5B-Instruct` quantized to `Q4_K_M` GGUF (`qwen2.5-1.5b-instruct-q4_k_m.gguf`, **1.12 GB**)
- **Official source:** [`Qwen/Qwen2.5-1.5B-Instruct-GGUF`](https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct-GGUF) (base card: [`Qwen/Qwen2.5-1.5B-Instruct`](https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct))
- **Parameters:** **1.54B** total (1.31B non-embedding), 28 layers, GQA — verified well under the 4B limit
- **License:** **Apache 2.0** (verified on official Hugging Face model card)
- **Runtime:** `llama-cpp-python` (CPU-only, `n_gpu_layers=0`, `n_ctx=4096`, `n_threads=4`, `temperature=0.1`)
- **Why chosen:** Strong instruction following for a 1.5B model, permissive Apache 2.0 license, small ~1.1 GB disk footprint, and ~2.6–2.8 GB total Python RSS RAM including embeddings — practical on a standard laptop with no GPU.

### Local Embedding Model
- **Model:** [`sentence-transformers/all-MiniLM-L6-v2`](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2) (~22M params, 384-dim vectors, Apache 2.0), run on CPU with `local_files_only=True` after initial cache.

### Public Document (≥ 40 Pages)
- **Title:** *School of Artificial Intelligence: Curriculum / Syllabus for Bachelor of Technology in Artificial Intelligence (Batch 2024–28)*
- **Original file:** `data/B.Tech-AI-Curriculum-AY-2024-28.pdf`
- **Publisher:** Bennett University, School of Artificial Intelligence (SoAI), Greater Noida, India
- **Source URL:** https://www.bennett.edu.in/wp-content/uploads/2024/09/B.Tech-AI-Curriculum-%E2%80%93-AY-2024-28.pdf
- **Pages / Text:** **359 pages** (356 non-empty, 663,618 extracted characters via `PyMuPDF`; OCR not needed)
- **Access date:** `2026-12-27`
- **License note:** No explicit open-content license (e.g., CC-BY) stated in the PDF; publicly posted official university syllabus used locally for educational/non-commercial evaluation only. See [`data/document_metadata.json`](data/document_metadata.json).

---

## Hardware & Software Requirements

- **Evaluation environment:** Windows 11, Intel Core i5-12450H (8 physical / 12 logical cores), 15.68 GB RAM, Python **3.12.10**, CPU-only, `llama-cpp-python 0.3.19`. The app and five pipeline checks were also verified locally on this Windows PC.
- **Minimum practical laptop specs:** Python 3.10+, 8 GB RAM recommended (~2.8 GB peak RSS observed during eval), ~3 GB free disk (model + venv + PDF + cached embeddings).

---

## Setup & Run in Under 10 Minutes

> Assumes Python 3.10+ and the GGUF model download complete normally.

```bash
# 1. Create and activate virtual environment
python3 -m venv .venv
source .venv/bin/activate

# 2. Install local dependencies (CPU-only PyTorch & prebuilt llama-cpp-python wheel)
pip install --upgrade pip
pip install faiss-cpu pymupdf rank-bm25 streamlit psutil pandas openpyxl pytest
pip install llama-cpp-python --only-binary=:all: --extra-index-url https://abetlen.github.io/llama-cpp-python/whl/cpu
pip install torch --index-url https://download.pytorch.org/whl/cpu
pip install sentence-transformers

# 3. Download the open-source <4B model locally (Apache 2.0, ~1.12 GB)
mkdir -p models
curl -sSL --fail \
  -o models/qwen2.5-1.5b-instruct-q4_k_m.gguf \
  "https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct-GGUF/resolve/main/qwen2.5-1.5b-instruct-q4_k_m.gguf"

# 4. Download the public 359-page AI curriculum PDF (excluded from git; see data/document_metadata.json)
curl -sSL --fail \
  -o data/B.Tech-AI-Curriculum-AY-2024-28.pdf \
  "https://www.bennett.edu.in/wp-content/uploads/2024/09/B.Tech-AI-Curriculum-%E2%80%93-AY-2024-28.pdf"

# 5. Ingest the 359-page PDF into page-tagged chunks (creates data/index/chunks_cs700_ov120.json)
python -m src.ingest --chunk-size 700 --chunk-overlap 120 --tag cs700_ov120

# 6. Run verification tests (also caches all-MiniLM-L6-v2 locally on first run)
pytest tests/test_pipeline.py -v

# 7. Launch the local Streamlit web app
streamlit run app/streamlit_app.py
```

### Reproducing the Evaluation & University Sheet

```bash
# Run the real 25-question evaluation (dense baseline & hybrid RRF)
python evaluation/run_evaluation.py --config baseline
python evaluation/run_evaluation.py --config improved

# Apply explicit rubric grades and export CSV/XLSX workbooks
python evaluation/grade_and_report.py

# Regenerate the 25-university CSV & XLSX scoring sheet
python university_research/build_sheet.py
```

*(Note: Runtime depends on hardware. The committed evaluation report records the Windows laptop measurements.)*

---

## Measured Evaluation Results (Honest Summary)

We tested **25 hand-written questions** (10 easy, 10 hard cross-page, 5 unanswerable) and changed **one variable only**: `dense` (FAISS cosine) → `hybrid` (FAISS + BM25 RRF, $k=60$). Full tables and grading rubric: [`docs/experiment_comparison.md`](docs/experiment_comparison.md) and [`evaluation/results/evaluation_sheet_combined.xlsx`](evaluation/results/evaluation_sheet_combined.xlsx).

| Metric | Baseline (`dense`) | Improved (`hybrid` RRF) | Delta |
|---|---:|---:|---:|
| Answer correctness — Easy (`/10`) | 4 / 10 (40.0%) | **5 / 10 (50.0%)** | +1 (+10.0 pp) |
| Answer correctness — Hard (`/10`) | 0 / 10 (0.0%) | 0 / 10 (0.0%) | 0 |
| **Answer correctness — Total (`/20`)** | **4 / 20 (20.0%)** | **5 / 20 (25.0%)** | **+1 (+5.0 pp)** |
| Expected-page hit rate (`/20`) | 15 / 20 (75.0%) | **17 / 20 (85.0%)** | +2 (+10.0 pp) |
| Citation correctness (`/20`) | 5 / 20 (25.0%) | 5 / 20 (25.0%) | 0 |
| Hallucinations / unsupported claims (`/25`) | 7 / 25 (28.0%) | 7 / 25 (28.0%) | 0 |
| **Unanswerable abstention (`/5`)** | **5 / 5 (100.0%)** | **4 / 5 (80.0%)** | **−1 (−20.0 pp)** |
| Avg total response time (s) | **8.053 s** | 8.713 s | +0.660 s |
| Peak process RSS (MB)\* | 2,789.9 MB | 2,654.0 MB | −135.9 MB\* |

*\*Baseline built & saved the FAISS index in-process; Hybrid loaded it from disk.*

See [`docs/failure_analysis.md`](docs/failure_analysis.md) for the three worst observed failures (`U03` fabricated `40%` on p123, `H08` fabricated textbooks, `H01`/`H05` table misread & arithmetic error) and concrete next fixes.

---

## Known Limitations

- **Flattened PDF tables:** `PyMuPDF` raw text extraction loses row/column grid alignment on multi-column credit tables, confusing the 1.5B model (`H01`, `H04`, `H07`).
- **1.5B SLM reasoning & citation compliance:** Small quantized models occasionally omit inline `[Page X]` tags, return terse page-only answers (`E08`, `H02`), fail arithmetic (`H05`), or hallucinate facts onto a valid retrieved page (`U03`).
- **Threshold tuning:** The `min_similarity_score=0.25` guard was too permissive (`U01–U05` scored `0.405–0.539`, while answerable Qs scored `0.553–0.853`). Raising it to ~`0.54` is the highest-leverage next fix.
- **CPU latency:** ~15–18 s/query on a 4-core CPU; slower on older dual-core laptops.

---

## Privacy & Local Data Flow

Once the model weights and embedding cache are downloaded:
- All PDF parsing (`PyMuPDF`), embedding (`all-MiniLM-L6-v2` with `local_files_only=True`), vector/BM25 search (`FAISS`/`rank-bm25`), and text generation (`llama-cpp-python`) execute **locally on this machine**.
- `HF_HUB_OFFLINE=1`, `TRANSFORMERS_OFFLINE=1`, and `HF_HUB_DISABLE_TELEMETRY=1` are set in [`src/retriever.py`](src/retriever.py).
- **Important caveat:** Keeping inference local reduces third-party data exposure, but true privacy still depends on disk encryption, OS access controls, securing `data/index/` files, and authenticating access if deployed on a shared campus server. See [`pitch/privacy_explainer.md`](pitch/privacy_explainer.md).

---

## Repository Map

```text
reducate-on-device-qa/
├── app/streamlit_app.py              # Local Streamlit web UI
├── src/                              # Config, ingest, retriever, LLM, RAG pipeline
├── data/
│   ├── B.Tech-AI-Curriculum-AY-2024-28.pdf
│   └── document_metadata.json
├── evaluation/
│   ├── questions.json                # 25 hand-written eval questions (10/10/5)
│   ├── run_evaluation.py             # Real local evaluation runner
│   ├── grade_and_report.py           # Strict rubric grading & CSV/XLSX export
│   └── results/                      # Raw JSONs, graded CSVs, combined XLSX, summary JSON
├── university_research/
│   ├── build_sheet.py                # Generates CSV + XLSX deterministically
│   ├── universities_scored.csv       # 25 Indian private universities w/ sources
│   ├── universities_scored.xlsx      # Formatted workbook + rubric tab
│   ├── methodology.md                # Feature definitions, weights, missing-evidence rule
│   └── top_five_analysis.md          # Top-5 evidence summary & caveats
├── pitch/
│   ├── video_script_3min.md          # 3-minute VC/CTO demo outline, shot list & script
│   └── privacy_explainer.md          # Plain-language on-device privacy explanation
├── docs/
│   ├── architecture.md               # Diagram & interview-friendly design choices
│   ├── experiment_comparison.md      # Full dense vs. hybrid RRF report
│   ├── failure_analysis.md           # 3 worst failures & concrete next fixes
│   └── submission_note_one_page.md   # Tools used, time spent placeholders & week-1 plan
├── tests/test_pipeline.py            # Ingestion, metadata, retrieval & LLM smoke tests
├── requirements.txt
└── .gitignore
```

---

## AI Tools Disclosure & Interview Readiness Note

- **AI tools used:** This project was built with assistance from **Antigravity** (AI coding assistant) for environment setup, modular code scaffolding, drafting documentation/rubric templates, running web searches for primary source URLs, executing local tests/evaluations, and compiling outputs. Zero paid inference APIs or cloud LLMs were used inside the assistant itself.
- **Note for the applicant:** Please review and personally verify every source link, code file, evaluation grade, and metric before submitting so you can explain every line and design trade-off confidently in a live interview.
