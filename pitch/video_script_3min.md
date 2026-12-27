# 3-Minute Demo & Pitch Video Outline / Script

**Target Audience:** University Vice Chancellor, Dean of Academics, or Enterprise CTO  
**Format:** Screen-recorded live local demo + presenter voiceover (3:00 total)

> **Note:** Record this **3-minute demo/pitch video** yourself, plus the **separate 1–2 minute applicant introduction video** required for all applicants. Do not exaggerate accuracy, security, or speed.

---

## Shot List & Timing

| Time | Segment | Visual / Shot | Goal |
|---|---|---|---|
| **0:00–0:20** | 1. The Problem | Slide or face-cam with 3 bullet callouts (syllabus PDFs, exam papers, HR/policy docs, cloud data risk) | Hook a VC/CTO with the confidentiality + verification problem |
| **0:20–1:20** | 2. Live Local Demo | Screen recording of **Curriculum Lens** (`streamlit run app/streamlit_app.py`) showing the local readiness badge, **Hybrid (meaning + keywords)** selection, live Q&A, clickable page citation, expanded passage, and abstention | Show answer, exact page citation, source passage, AND abstention |
| **1:20–2:10** | 3. On-Device Privacy | Clean 1-slide diagram: Document → Local Embeddings → FAISS/BM25 → Local 1.5B SLM (all inside laptop/server; no third-party API) | Plain-language explanation with honest security caveats |
| **2:10–2:40** | 4. Honest Evaluation | Slide showing the real before/after table (dense vs. hybrid) from this Windows PC + 1 observed limitation (`U03` / hard table queries) | Build credibility through measurement, not hype |
| **2:40–3:00** | 5. Pilot Proposal | Closing slide with 4-week scoped pilot offer & contact | Clear, low-risk next step |

---

## Spoken Script

### 0:00–0:20 — The Problem (VC / CTO Hook)
> "Universities and enterprises sit on thousands of pages of handbooks, curricula, exam policies, and internal SOPs. Teams want fast answers from those documents — but uploading sensitive academic records, draft question papers, or proprietary policies to a third-party cloud chatbot creates real privacy, compliance, and cost risks. And generic chatbots often invent answers with no page proof."

### 0:20–1:20 — Live Local Demo
> "Here is **Curriculum Lens**, our on-device document assistant running **completely locally** on a standard laptop CPU (Intel Core i5-12450H, no GPU) — no OpenAI key, no paid API, and no cloud inference. It uses a 1.5-billion-parameter open-source model (`Qwen2.5-1.5B-Instruct`, Apache 2.0, quantized to ~1.1 GB) over a real 359-page public B.Tech AI curriculum PDF."
>
> *(Switch **Search method** to **Hybrid (meaning + keywords)**. Click **ML prerequisites** — `"What are the prerequisites for Machine Learning (ABAI2005L)?"` — and click **Search document**.)*
> "It retrieves matching passages locally using hybrid FAISS vector + BM25 keyword search. Here is the concise answer (`ABAI1001L` and `ABAI1008L`), the validated **cited page chip (`p. 59`)**, and — most importantly — the **Supporting passages** section right underneath so a faculty member or auditor can verify every claim against the exact PDF text."
>
> *(Now click **Tuition fee (not in PDF)** — `"What is the annual tuition fee for the B.Tech AI program?"` — and click **Search document**.)*
> "And when the answer is not in the PDF, the assistant doesn't guess — it shows a calm **Not found in this document** state with zero fabricated citations. That abstention behavior matters as much as accuracy."

### 1:20–2:10 — On-Device Privacy in Plain Language
> "Why does running on-device matter? Imagine keeping a locked filing cabinet inside your own office instead of mailing photocopies to an outside vendor. Every step here — reading the PDF, indexing passages, and running the language model — stays inside your own machine or campus server. Keeping inference local **reduces** the data sent to third parties and removes per-token API fees. At the same time, local AI isn't magic security on its own: real-world privacy still depends on device encryption, access controls, OS patching, and who can log into the machine."

### 2:10–2:40 — Honest Evaluation Results & Limitation
> "Instead of showing a cherry-picked demo, we tested the assistant on **25 hand-written questions**: 10 easy, 10 hard cross-page questions, and 5 unanswerable questions — changing **one** variable: `dense` vector search vs. `hybrid` FAISS + BM25 search."
>
> *(Show real measured table from `docs/experiment_comparison.md` on this Windows PC:)*
> "Moving from dense to hybrid lifted expected-page recall from **75% (15/20) to 85% (17/20)** and easy-question correctness from **40% (4/10) to 50% (5/10)** — **20% to 25% overall (4/20 → 5/20)** — with average response time rising slightly from **8.05 s to 8.71 s** and peak memory staying under **2.4 GB RAM**. Citation correctness stayed at **25% (5/20)** with **0 fabricated page numbers** outside retrieved context.
>
> And here is our honest limitation: **hard multi-table questions stayed at 0/10**, and on one unanswerable attendance question (`U03`), hybrid search pulled an unrelated page and the 1.5B model invented a `40%` rule — dropping abstention from **5/5 (100%) to 4/5 (80%)**. That is why we always show source passages beside the answer and why our next fixes are table-aware parsing, tighter similarity cutoffs, and numeric groundedness checks."

### 2:40–3:00 — Close & Pilot Proposal
> "We don't recommend replacing your campus systems overnight. Our proposal is a **4-week, low-risk pilot** with one department or policy team: load 3–5 internal documents on your own workstation or on-prem server, co-design 30 benchmark questions with your staff, measure accuracy and latency honestly, and decide together whether to expand. Thank you."
