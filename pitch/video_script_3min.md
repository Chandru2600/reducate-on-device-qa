# 3-Minute Demo & Pitch Video Outline / Script

**Target Audience:** University Vice Chancellor, Dean of Academics, or Enterprise CTO  
**Format:** Screen-recorded live local demo + presenter voiceover (3:00 total)

> **Honest framing note:** Replace `[ADD ACTUAL ...]` brackets with your real recorded metrics from `docs/experiment_comparison.md` (already measured in this repo). Do not exaggerate accuracy, security, or speed.

---

## Shot List & Timing

| Time | Segment | Visual / Shot | Goal |
|---|---|---|---|
| **0:00–0:20** | 1. The Problem | Slide or face-cam with 3 bullet callouts (syllabus PDFs, exam papers, HR/policy docs, cloud data risk) | Hook a VC/CTO with the confidentiality + verification problem |
| **0:20–1:20** | 2. Live Local Demo | Screen recording of `streamlit run app/streamlit_app.py` (show terminal/offline mode badge + real Q&A) | Show answer, exact page citation, expandable passage, AND abstention |
| **1:20–2:10** | 3. On-Device Privacy | Clean 1-slide diagram: Document -> Local Embeddings -> FAISS/BM25 -> Local 1.5B SLM (all inside laptop/server; no third-party API) | Plain-language explanation with honest security caveats |
| **2:10–2:40** | 4. Honest Evaluation | Slide showing the real before/after table (dense vs. hybrid) + 1 observed limitation | Build credibility through measurement, not hype |
| **2:40–3:00** | 5. Pilot Proposal | Closing slide with 4-week scoped pilot offer & contact | Clear, low-risk next step |

---

## Spoken Script

### 0:00–0:20 — The Problem (VC / CTO Hook)
> "Universities and enterprises sit on thousands of pages of handbooks, curricula, exam policies, and internal SOPs. Teams want fast answers from those documents — but uploading sensitive academic records, draft question papers, or proprietary policies to a third-party cloud chatbot creates real privacy, compliance, and cost risks. And generic chatbots often invent answers with no page proof."

### 0:20–1:20 — Live Local Demo
> "Here is our on-device document assistant running **completely locally** on a standard CPU — no OpenAI key, no paid API, and no cloud inference. It uses a 1.5-billion-parameter open-source model (`Qwen2.5-1.5B-Instruct`, Apache 2.0, quantized to ~1.1 GB) over a real 359-page public B.Tech AI curriculum PDF."
>
> *(Type: **"What is the assessment scheme for Deep Learning (ABAI2008L)?"** and click **Ask Document**.)*
> "Notice the live status: *Searching this document…* — it retrieves matching passages locally using hybrid FAISS vector + BM25 keyword search. Here is the concise answer, the **cited PDF page number**, and — most importantly — the **expandable source passage** so a faculty member or auditor can verify every claim right next to the answer."
>
> *(Now type: **"What is the annual tuition fee in INR for the B.Tech in AI program?"** and click **Ask Document**.)*
> "And when the answer is not in the PDF, the assistant doesn't guess — it says: *'I could not find this in the document.'* That abstention behavior matters as much as accuracy."

### 1:20–2:10 — On-Device Privacy in Plain Language
> "Why does running on-device matter? Imagine keeping a locked filing cabinet inside your own office instead of mailing photocopies to an outside vendor. Every step here — reading the PDF, indexing passages, and running the language model — stays inside your own machine or campus server. Keeping inference local **reduces** the data sent to third parties and removes per-token API fees. At the same time, local AI isn't magic security on its own: real-world privacy still depends on device encryption, access controls, OS patching, and who can log into the machine."

### 2:10–2:40 — Honest Evaluation Results & Limitation
> "Instead of showing a cherry-picked demo, we tested the assistant on **25 hand-written questions**: 10 easy, 10 hard cross-page questions, and 5 unanswerable questions — then changed **one** variable: moving from dense-only vector search to hybrid FAISS + BM25 search."
>
> *(Show real results table from `docs/experiment_comparison.md`.)*
> "Read out exact measured numbers for correctness, citation accuracy, abstention rate, hallucinations, latency, and RAM. And one honest limitation: on multi-part, cross-page synthesis questions, a 1.5B CPU model can still miss details or take several seconds per answer — which is why source passages are always shown alongside the response."

### 2:40–3:00 — Close & Pilot Proposal
> "We don't recommend replacing your campus systems overnight. Our proposal is a **4-week, low-risk pilot** with one department or policy team: load 3–5 internal documents on your own workstation or on-prem server, co-design 30 benchmark questions with your staff, measure accuracy and latency honestly, and decide together whether to expand. Thank you."
