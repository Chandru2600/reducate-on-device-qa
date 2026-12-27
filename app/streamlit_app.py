"""Local On-Device Document Question-Answering Assistant (Streamlit UI).

Runs 100% locally with zero external API calls, cloud inference, or telemetry.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import streamlit as st

# Ensure project root is importable when running `streamlit run app/streamlit_app.py`
ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from src.config import (
    DEFAULT_CHUNK_OVERLAP,
    DEFAULT_CHUNK_SIZE,
    DEFAULT_RETRIEVAL_MODE,
    DEFAULT_TOP_K,
    EMBEDDING_MODEL_NAME,
    INDEX_DIR,
    LLM_LICENSE,
    LLM_MODEL_NAME,
    LLM_MODEL_PATH,
    LLM_PARAMS,
    METADATA_PATH,
    MIN_SIMILARITY_SCORE,
    PDF_PATH,
)
from src.ingest import ingest_pdf, load_chunks
from src.llm import LocalLLM
from src.rag_pipeline import LocalRAGPipeline
from src.retriever import LocalRetriever


st.set_page_config(
    page_title="On-Device AI Document Assistant",
    page_icon="📄",
    layout="wide",
)


def load_metadata() -> dict:
    if METADATA_PATH.exists():
        with METADATA_PATH.open("r", encoding="utf-8") as f:
            return json.load(f)
    return {}


@st.cache_resource(show_spinner=False)
def get_retriever(chunk_size: int, chunk_overlap: int) -> tuple[LocalRetriever | None, str]:
    tag = f"cs{chunk_size}_ov{chunk_overlap}"
    chunk_file = INDEX_DIR / f"chunks_{tag}.json"
    try:
        if chunk_file.exists():
            chunks = load_chunks(chunk_file)
        else:
            if not PDF_PATH.exists():
                return None, f"PDF not found at `{PDF_PATH}`. Place the document in `data/` first."
            _, chunks = ingest_pdf(
                pdf_path=PDF_PATH,
                chunk_size=chunk_size,
                chunk_overlap=chunk_overlap,
                index_dir=INDEX_DIR,
                tag=tag,
            )
        retriever = LocalRetriever(
            chunks=chunks,
            embedding_model_name=EMBEDDING_MODEL_NAME,
            index_dir=INDEX_DIR,
            tag=tag,
            offline=True,
        )
        return retriever, ""
    except Exception as exc:
        return None, f"Failed to load document/index locally: {exc}"


@st.cache_resource(show_spinner=False)
def get_llm() -> tuple[LocalLLM | None, str]:
    if not LLM_MODEL_PATH.exists():
        return (
            None,
            f"Local model file missing at `{LLM_MODEL_PATH}`. "
            "Follow README.md to download `qwen2.5-1.5b-instruct-q4_k_m.gguf` locally.",
        )
    try:
        return LocalLLM(model_path=LLM_MODEL_PATH), ""
    except Exception as exc:
        return None, f"Failed to load local language model: {exc}"


def main() -> None:
    meta = load_metadata()

    st.title("On-Device Document Q&A Assistant")
    st.caption(
        "Runs 100% locally on this machine using an open-source <4B parameter model "
        "(`Qwen2.5-1.5B-Instruct`, Q4_K_M GGUF), local embeddings, and FAISS/BM25 search. "
        "No paid APIs, cloud inference, or telemetry."
    )

    with st.sidebar:
        st.header("Document & Model")
        if meta:
            st.markdown(f"**Document:** {meta.get('original_filename', PDF_PATH.name)}")
            st.markdown(f"**Publisher:** {meta.get('publisher_owner', 'Unknown')}")
            st.markdown(f"**Pages:** {meta.get('page_count', 'Unknown')}")
            st.markdown(f"**Accessed:** {meta.get('download_access_date', 'Unknown')}")
        else:
            st.warning("`data/document_metadata.json` not found.")

        st.divider()
        st.markdown(f"**Model:** {LLM_MODEL_NAME}")
        st.markdown(f"**Parameters:** {LLM_PARAMS}")
        st.markdown(f"**License:** {LLM_LICENSE}")
        st.markdown(f"**Embeddings:** `{EMBEDDING_MODEL_NAME}`")
        st.markdown("**Network mode:** Local-only (offline)")

        st.divider()
        st.header("Retrieval Settings")
        retrieval_mode = st.selectbox(
            "Retrieval method",
            options=["hybrid", "dense"],
            index=0 if DEFAULT_RETRIEVAL_MODE == "hybrid" else 1,
            help="Dense = FAISS cosine similarity. Hybrid = FAISS + BM25 via Reciprocal Rank Fusion.",
        )
        chunk_size = st.selectbox(
            "Chunk size (chars)",
            options=[700, 1200],
            index=0 if DEFAULT_CHUNK_SIZE == 700 else 1,
            help="Compare baseline (700 chars) against larger context chunks (1200 chars).",
        )
        top_k = st.slider("Retrieved passages (top-k)", min_value=2, max_value=8, value=DEFAULT_TOP_K)
        min_sim = st.slider(
            "Minimum cosine similarity (abstention guard)",
            min_value=0.10,
            max_value=0.50,
            value=MIN_SIMILARITY_SCORE,
            step=0.05,
            help="If the best retrieved passage scores below this threshold, the assistant abstains.",
        )

    chunk_overlap = DEFAULT_CHUNK_OVERLAP if chunk_size == 700 else 200
    retriever, retriever_err = get_retriever(chunk_size, chunk_overlap)
    llm, llm_err = get_llm()

    if retriever_err:
        st.error(retriever_err)
    if llm_err:
        st.warning(llm_err)

    st.info(
        "Citations point to **retrieved PDF page numbers** inside the loaded document — "
        "not external truth. Always verify answers against the expandable source passages below."
    )

    sample_questions = [
        "What are the prerequisites for Machine Learning (ABAI2005L)?",
        "What is the assessment scheme for Deep Learning (ABAI2008L)?",
        "What is the annual tuition fee for the B.Tech AI program?",
    ]
    with st.expander("Try a sample question"):
        cols = st.columns(len(sample_questions))
        for i, sq in enumerate(sample_questions):
            if cols[i].button(sq, key=f"sample_{i}", use_container_width=True):
                st.session_state["question_input"] = sq

    question = st.text_input(
        "Ask a question about the B.Tech AI Curriculum (AY 2024–28):",
        key="question_input",
        placeholder="e.g., How many credits are required for graduation according to the Course Overview?",
    )

    ask_clicked = st.button("Ask Document", type="primary")

    if ask_clicked:
        if not question or not question.strip():
            st.warning("Please enter a non-empty question.")
            return
        if retriever is None:
            st.error("Document retriever is unavailable. Fix the loading error above and retry.")
            return

        pipeline = LocalRAGPipeline(
            retriever=retriever,
            llm=llm,
            min_similarity_score=min_sim,
        )

        with st.status("Searching this document...", expanded=True) as status:
            st.write(f"Running local `{retrieval_mode}` search over {len(retriever.chunks)} indexed chunks...")
            resp = pipeline.answer(
                question=question,
                top_k=top_k,
                retrieval_mode=retrieval_mode,
            )
            if resp.abstained:
                status.update(label="Search complete — insufficient evidence found", state="complete")
            else:
                status.update(label="Search complete — answer generated locally", state="complete")

        st.subheader("Answer")
        if resp.abstained:
            st.warning(resp.answer)
        else:
            st.markdown(resp.answer)

        if resp.warning:
            st.caption(f"Note: {resp.warning}")

        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Cited Page(s)", ", ".join(map(str, resp.cited_pages)) if resp.cited_pages else "None")
        m2.metric("Retrieved Page(s)", ", ".join(map(str, resp.retrieved_pages)) if resp.retrieved_pages else "None")
        m3.metric("Top Cosine Similarity", f"{resp.top_dense_score:.3f}")
        m4.metric("Response Time", f"{resp.total_time_s:.2f} s")

        st.subheader("Supporting Source Passages")
        if not resp.passages:
            st.write("No passages retrieved.")
        else:
            for rc in resp.passages:
                score_label = (
                    f"RRF={rc.score:.4f} | Cosine={rc.dense_score:.3f} | BM25={rc.bm25_score:.2f}"
                    if retrieval_mode == "hybrid"
                    else f"Cosine={rc.dense_score:.3f}"
                )
                header = f"Rank {rc.rank} — PDF Page {rc.chunk.page_number} ({score_label})"
                with st.expander(header, expanded=(rc.rank == 1)):
                    st.text(rc.chunk.text)
                    st.caption(
                        f"Source: `{rc.chunk.source_file}` | Chunk ID: `{rc.chunk.chunk_id}` | "
                        f"Chars {rc.chunk.char_start}–{rc.chunk.char_end}"
                    )


if __name__ == "__main__":
    main()
