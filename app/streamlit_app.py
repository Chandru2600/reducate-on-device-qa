"""Curriculum Lens — Local On-Device Document Q&A Assistant (Streamlit UI).

Runs 100% locally with zero external API calls, cloud inference, or telemetry.
Reuses all existing ingestion, retrieval, citation-checking, and LLM modules in `src/`.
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

from app.ui_helpers import (
    CUSTOM_CSS,
    EXAMPLE_QUESTIONS,
    friendly_llm_error,
    friendly_retriever_error,
    render_answer_card,
    render_callout,
    render_document_card,
    render_header,
    render_passage_html,
    render_retrieval_details,
)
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
    page_title="Curriculum Lens",
    layout="wide",
    initial_sidebar_state="collapsed",
)


def load_metadata() -> dict:
    if METADATA_PATH.exists():
        try:
            with METADATA_PATH.open("r", encoding="utf-8") as f:
                return json.load(f)
        except (OSError, json.JSONDecodeError):
            return {}
    return {}


@st.cache_resource(show_spinner=False)
def get_retriever(chunk_size: int, chunk_overlap: int) -> tuple[LocalRetriever | None, tuple[str, str] | None]:
    tag = f"cs{chunk_size}_ov{chunk_overlap}"
    chunk_file = INDEX_DIR / f"chunks_{tag}.json"
    try:
        if chunk_file.exists():
            chunks = load_chunks(chunk_file)
        else:
            if not PDF_PATH.exists():
                return (
                    None,
                    (
                        "Curriculum PDF is missing",
                        "Place B.Tech-AI-Curriculum-AY-2024-28.pdf inside the data/ folder "
                        "(see README.md for the official URL), then refresh this page.",
                    ),
                )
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
        return retriever, None
    except Exception as exc:
        return None, friendly_retriever_error(exc)


@st.cache_resource(show_spinner=False)
def get_llm() -> tuple[LocalLLM | None, tuple[str, str] | None]:
    if not LLM_MODEL_PATH.exists():
        return (
            None,
            (
                "Local language model file is missing",
                "Download qwen2.5-1.5b-instruct-q4_k_m.gguf into the models/ folder using "
                "the command in README.md, then refresh this page.",
            ),
        )
    try:
        return LocalLLM(model_path=LLM_MODEL_PATH), None
    except Exception as exc:
        return None, friendly_llm_error(exc)


def _select_example(question_text: str) -> None:
    st.session_state["question_input"] = question_text
    st.session_state["validation_error"] = ""


def _clear_workspace() -> None:
    st.session_state["question_input"] = ""
    st.session_state["last_response"] = None
    st.session_state["last_settings"] = None
    st.session_state["validation_error"] = ""
    st.session_state["runtime_error"] = None


def main() -> None:
    st.markdown(CUSTOM_CSS, unsafe_allow_html=True)

    # Initialize session state keys once
    st.session_state.setdefault("question_input", "")
    st.session_state.setdefault("last_response", None)
    st.session_state.setdefault("last_settings", None)
    st.session_state.setdefault("validation_error", "")
    st.session_state.setdefault("runtime_error", None)
    st.session_state.setdefault("retrieval_mode", DEFAULT_RETRIEVAL_MODE)
    st.session_state.setdefault("chunk_size", DEFAULT_CHUNK_SIZE)
    st.session_state.setdefault("top_k", DEFAULT_TOP_K)
    st.session_state.setdefault("min_sim", MIN_SIMILARITY_SCORE)

    meta = load_metadata()

    # Load local retriever & LLM using the current chunk setting
    chunk_size = int(st.session_state["chunk_size"])
    chunk_overlap = DEFAULT_CHUNK_OVERLAP if chunk_size == 700 else 200
    retriever, retriever_err = get_retriever(chunk_size, chunk_overlap)
    llm, llm_err = get_llm()

    model_ready = llm is not None
    index_ready = retriever is not None
    chunk_count = len(retriever.chunks) if retriever is not None else 0

    # 1. Masthead
    st.markdown(
        render_header(model_ready=model_ready, index_ready=index_ready, chunk_count=chunk_count),
        unsafe_allow_html=True,
    )

    # 2. Main two-column workspace (main reading/query column + side context/controls column)
    main_col, side_col = st.columns([1.85, 0.95], gap="large")

    # Side column rendered first for clean variable capture; Streamlit still stacks main on top on narrow screens
    with side_col:
        st.markdown(
            render_document_card(
                meta=meta,
                fallback_filename=PDF_PATH.name,
                embedding_model_name=EMBEDDING_MODEL_NAME,
                model_name=LLM_MODEL_NAME,
                model_params=LLM_PARAMS,
                model_license=LLM_LICENSE,
                model_ready=model_ready,
                index_ready=index_ready,
                chunk_count=chunk_count,
            ),
            unsafe_allow_html=True,
        )

        st.markdown('<p class="cl-controls-header">Retrieval settings</p>', unsafe_allow_html=True)

        retrieval_mode = st.radio(
            "Search method",
            options=["dense", "hybrid"],
            key="retrieval_mode",
            format_func=lambda m: (
                "Dense (meaning)" if m == "dense" else "Hybrid (meaning + keywords)"
            ),
            captions=[
                "Vector similarity for general topic questions.",
                "Combines meaning and exact terms — helpful for course codes like ABAI2005L.",
            ],
        )

        st.selectbox(
            "Passage length",
            options=[700, 1200],
            key="chunk_size",
            format_func=lambda n: f"{n:,} characters ({'standard' if n == 700 else 'wider context'})",
            help="Controls how much text each indexed excerpt contains. Standard (700) keeps passages focused; 1,200 keeps larger tables together.",
        )

        top_k = st.slider(
            "Passages to inspect",
            min_value=2,
            max_value=8,
            key="top_k",
            help="How many top-matching excerpts are retrieved from the PDF for each question.",
        )

        min_sim = st.slider(
            "Minimum match score",
            min_value=0.10,
            max_value=0.50,
            step=0.05,
            key="min_sim",
            help="If the best passage falls below this cosine similarity cutoff, the assistant declines to answer instead of guessing.",
        )

        st.markdown(
            '<p class="cl-controls-note">'
            "Citations refer to PDF page numbers inside this document — always check the exact passages beneath each answer."
            "</p>",
            unsafe_allow_html=True,
        )

    # Re-resolve chunk_size in case user switched it in side_col during this run
    active_chunk_size = int(st.session_state["chunk_size"])
    if active_chunk_size != chunk_size:
        chunk_overlap = DEFAULT_CHUNK_OVERLAP if active_chunk_size == 700 else 200
        retriever, retriever_err = get_retriever(active_chunk_size, chunk_overlap)

    with main_col:
        # Visible, calm setup error banners if model or index failed to load
        if retriever_err:
            st.markdown(render_callout(retriever_err[0], retriever_err[1], kind="error"), unsafe_allow_html=True)
        if llm_err:
            st.markdown(render_callout(llm_err[0], llm_err[1], kind="warn"), unsafe_allow_html=True)

        # Question composer (Enter key submits cleanly via st.form)
        with st.form(key="qa_form", clear_on_submit=False):
            question = st.text_input(
                "Ask a question about this curriculum",
                key="question_input",
                placeholder="e.g., What are the prerequisites for Machine Learning (ABAI2005L)?",
            )
            btn_col, clear_col, _ = st.columns([0.34, 0.22, 0.44])
            with btn_col:
                submitted = st.form_submit_button(
                    "Search document",
                    type="primary",
                    use_container_width=True,
                )
            with clear_col:
                st.form_submit_button(
                    "Clear",
                    type="secondary",
                    use_container_width=True,
                    on_click=_clear_workspace,
                )

        # Verified example question suggestions
        st.markdown('<p class="cl-section-label">Try an example</p>', unsafe_allow_html=True)
        ex_cols = st.columns(2)
        for i, (label, q_text) in enumerate(EXAMPLE_QUESTIONS):
            with ex_cols[i % 2]:
                st.button(
                    f"{label}  —  {q_text}" if len(q_text) < 42 else label,
                    key=f"example_q_{i}",
                    help=q_text,
                    use_container_width=True,
                    on_click=_select_example,
                    args=(q_text,),
                )

        # Handle submission using existing backend pipeline
        if submitted:
            st.session_state["runtime_error"] = None
            if not question or not question.strip():
                st.session_state["validation_error"] = "Enter a question about the curriculum before searching."
            elif retriever is None:
                st.session_state["validation_error"] = ""
                st.session_state["runtime_error"] = (
                    "Document index is not available",
                    "Resolve the setup message above so the curriculum PDF and index can load, then try again.",
                )
            else:
                st.session_state["validation_error"] = ""
                pipeline = LocalRAGPipeline(
                    retriever=retriever,
                    llm=llm,
                    min_similarity_score=float(min_sim),
                )
                with st.status("Searching curriculum and drafting answer...", expanded=False) as status:
                    try:
                        resp = pipeline.answer(
                            question=question,
                            top_k=int(top_k),
                            retrieval_mode=retrieval_mode,
                        )
                    except Exception:
                        status.update(label="Search failed", state="error")
                        st.session_state["runtime_error"] = (
                            "Something went wrong while running the local query",
                            "Try shortening the question, closing other heavy applications to free RAM, "
                            "or restarting the Streamlit app.",
                        )
                    else:
                        st.session_state["last_response"] = resp
                        st.session_state["last_settings"] = {
                            "retrieval_mode": retrieval_mode,
                            "chunk_size": active_chunk_size,
                            "top_k": int(top_k),
                            "min_sim": float(min_sim),
                        }
                        if resp.abstained:
                            status.update(label="Complete — not found in this document", state="complete")
                        else:
                            status.update(label="Complete — answer and sources ready", state="complete")

        # Inline empty-question or runtime error messages
        if st.session_state["validation_error"]:
            st.markdown(
                render_callout(
                    "Question required",
                    st.session_state["validation_error"],
                    kind="warn",
                ),
                unsafe_allow_html=True,
            )

        if st.session_state["runtime_error"]:
            err_title, err_body = st.session_state["runtime_error"]
            st.markdown(render_callout(err_title, err_body, kind="error"), unsafe_allow_html=True)

        # Render Answer + Evidence + tucked Retrieval details
        resp = st.session_state["last_response"]
        if resp is None:
            st.markdown(
                '<div class="cl-empty-state">'
                '  <p class="cl-empty-title">Start with a specific syllabus question</p>'
                '  <p class="cl-empty-body">'
                '    Ask about prerequisites, credit requirements, course codes, textbooks, or grading schemes. '
                '    Every answer is paired with the exact PDF passages retrieved locally so you can verify claims directly.'
                '  </p>'
                '</div>',
                unsafe_allow_html=True,
            )
        else:
            st.markdown(render_answer_card(resp), unsafe_allow_html=True)

            used = st.session_state["last_settings"] or {
                "retrieval_mode": retrieval_mode,
                "chunk_size": active_chunk_size,
                "top_k": int(top_k),
                "min_sim": float(min_sim),
            }

            # Evidence panel (kept clearly separate from the model's answer)
            best_page = resp.passages[0].chunk.page_number if resp.passages else None
            count_label = (
                f"{len(resp.passages)} passage{'s' if len(resp.passages) != 1 else ''} retrieved"
                + (f" · Best match on p. {best_page}" if best_page is not None else "")
            )
            st.markdown(
                '<div class="cl-evidence-header">'
                '  <h2 class="cl-section-heading">Supporting passages</h2>'
                f'  <p class="cl-section-meta">{count_label}</p>'
                '</div>',
                unsafe_allow_html=True,
            )

            if not resp.passages:
                st.markdown(
                    '<p class="cl-empty-body">No matching passages were retrieved from the document.</p>',
                    unsafe_allow_html=True,
                )
            else:
                seen_anchors: set[int] = set()
                cited_set = set(resp.cited_pages)
                for rc in resp.passages:
                    p_num = rc.chunk.page_number
                    if p_num not in seen_anchors:
                        st.markdown(
                            f'<span id="evidence-page-{p_num}" class="cl-evidence-anchor"></span>',
                            unsafe_allow_html=True,
                        )
                        seen_anchors.add(p_num)

                    is_best = rc.rank == 1
                    role_label = "Best match" if is_best else f"Rank {rc.rank}"
                    cited_suffix = " · Cited" if p_num in cited_set else ""
                    header = f"PDF p. {p_num}  ·  {role_label}{cited_suffix}"
                    expanded = is_best or (p_num in cited_set and not resp.abstained)

                    with st.expander(header, expanded=expanded):
                        st.markdown(
                            render_passage_html(rc.chunk.text, is_best=is_best),
                            unsafe_allow_html=True,
                        )
                        st.markdown(
                            f'<p class="cl-passage-meta">'
                            f'{rc.chunk.source_file} · Chunk {rc.chunk.chunk_id} · '
                            f'chars {rc.chunk.char_start}–{rc.chunk.char_end}'
                            f'</p>',
                            unsafe_allow_html=True,
                        )

            # Technical retrieval metrics tucked into a compact disclosure
            with st.expander("Retrieval details", expanded=False):
                st.markdown(
                    render_retrieval_details(
                        resp=resp,
                        retrieval_mode=str(used["retrieval_mode"]),
                        chunk_size=int(used["chunk_size"]),
                        top_k=int(used["top_k"]),
                        min_sim=float(used["min_sim"]),
                    ),
                    unsafe_allow_html=True,
                )


if __name__ == "__main__":
    main()
