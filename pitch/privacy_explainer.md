# Why On-Device AI Matters for Sensitive Data (Plain-Language Guide)

## The Short Answer

When you paste an exam paper, student record, HR policy, or internal contract into a cloud AI chatbot, that text travels over the internet to another company's servers. Running the AI model **on-device** means the reading, searching, and answering all happen on your own laptop or campus server — **your document text never leaves the machine during inference**.

## Everyday Analogy

Think of **cloud AI** like mailing a photocopy of a confidential folder to an outside assistant and asking them to read it and mail back a summary. Even if the assistant is trustworthy, the folder left your building, crossed a public road, and sat on someone else's desk.

Think of **on-device AI** like hiring a compact, trained assistant who works **inside your own locked office**. They read the folder at your desk, write a short answer with exact page numbers, and never walk out the door with the pages.

## What Changes Technically in This App

| Step | Cloud Chatbot | This On-Device Assistant |
|---|---|---|
| PDF text extraction | Often uploaded to vendor storage | Local Python (`PyMuPDF`) on your disk |
| Search & indexing | Hosted vector database | Local `all-MiniLM-L6-v2` embeddings + local `FAISS` & `BM25` |
| Answer generation | Remote API call (e.g., paid cloud LLM) | Local `Qwen2.5-1.5B-Instruct` (Q4_K_M GGUF) via `llama.cpp` |
| Per-question cost | Metered per token | Zero API cost after local setup |
| Internet needed during Q&A | Always required | Not required once model & index are downloaded |

## Honest Security Caveat (What Local AI Does *and Does Not* Solve)

Running inference locally **reduces third-party data exposure** — you stop sending sensitive text to external inference providers and avoid vendor retention or cross-border processing risks for prompts.

However, **on-device AI does NOT guarantee total security by itself.** Actual privacy and compliance still depend on:

1. **Device security:** Full-disk encryption, screen lock, up-to-date OS patches, and malware protection on the laptop or server.
2. **Storage hygiene:** Where original PDFs, extracted chunk files (`data/index/`), and saved logs or chat histories are stored and who can read them.
3. **Access controls:** Ensuring only authorized faculty, staff, or students can access the machine or local web app (Streamlit has no built-in user authentication out of the box).
4. **Physical & backup controls:** Securing backups, removable drives, and screenshots.
5. **Initial download provenance:** Verifying you download open-source models and packages from official sources (e.g., Hugging Face `Qwen/` repo) before disconnecting.

For a university or enterprise deployment, local inference is therefore **one strong privacy layer** — best combined with campus IT policies, role-based access control, and encrypted storage.
