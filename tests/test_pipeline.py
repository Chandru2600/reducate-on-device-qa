"""Verification tests for PDF ingestion, page metadata, retrieval, guardrails, and local LLM."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from src.config import LLM_MODEL_PATH, METADATA_PATH, PDF_PATH
from src.ingest import chunk_pages, extract_pdf_pages
from src.llm import LocalLLM
from src.rag_pipeline import extract_cited_pages, is_abstention_text
from src.retriever import LocalRetriever


def test_pdf_and_metadata_exist() -> None:
    assert PDF_PATH.exists(), f"Missing PDF at {PDF_PATH}"
    assert METADATA_PATH.exists(), f"Missing metadata at {METADATA_PATH}"
    meta = json.loads(METADATA_PATH.read_text(encoding="utf-8"))
    assert meta["page_count"] >= 40


def test_ingestion_preserves_page_numbers() -> None:
    pages = extract_pdf_pages(PDF_PATH)
    assert len(pages) >= 40
    assert pages[0].page_number == 1
    assert pages[-1].page_number == len(pages)
    non_empty = sum(1 for p in pages if len(p.text) > 50)
    assert non_empty >= 40

    chunks = chunk_pages(pages[:25], source_file=PDF_PATH.name, chunk_size=700, chunk_overlap=120)
    assert len(chunks) > 20
    assert all(1 <= c.page_number <= 25 for c in chunks)
    assert all(c.source_file == PDF_PATH.name for c in chunks)


def test_retrieval_dense_and_hybrid() -> None:
    pages = extract_pdf_pages(PDF_PATH)
    # Use first 20 pages for a fast deterministic unit test
    chunks = chunk_pages(pages[:20], source_file=PDF_PATH.name, chunk_size=700, chunk_overlap=120)
    retriever = LocalRetriever(
        chunks=chunks,
        tag="pytest_smoke",
        offline=False,
    )
    dense_hits = retriever.retrieve("ABAI2005L Machine Learning prerequisites", top_k=3, mode="dense")
    hybrid_hits = retriever.retrieve("ABAI2005L Machine Learning prerequisites", top_k=3, mode="hybrid")
    assert len(dense_hits) == 3
    assert len(hybrid_hits) == 3
    assert any(h.chunk.page_number == 12 for h in hybrid_hits), (
        f"Expected page 12 in hybrid hits, got {[h.chunk.page_number for h in hybrid_hits]}"
    )


def test_citation_and_abstention_helpers() -> None:
    assert extract_cited_pages("See [Page 12] and Page 59 for details [Page 12].") == [12, 59]
    assert is_abstention_text("I could not find this in the document.")
    assert not is_abstention_text("Machine Learning (ABAI2005L) carries 4 credits [Page 12].")


def test_local_llm_connectivity() -> None:
    assert LLM_MODEL_PATH.exists(), f"Local model not downloaded at {LLM_MODEL_PATH}"
    llm = LocalLLM(model_path=LLM_MODEL_PATH, n_ctx=1024, max_tokens=32)
    out = llm.generate(
        system_prompt="Reply with exactly one word.",
        user_prompt="Say READY.",
        temperature=0.0,
        max_tokens=16,
    )
    assert len(str(out["text"])) > 0
