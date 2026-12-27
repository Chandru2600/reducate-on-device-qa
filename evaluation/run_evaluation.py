"""Reproducible evaluation runner for baseline vs. improved RAG configurations.

Runs all 25 questions through the real local pipeline (FAISS/BM25 + Qwen2.5-1.5B-Instruct
GGUF via llama-cpp-python), records exact outputs, cited pages, retrieved pages,
timings, and RSS memory usage measured with psutil.
"""

from __future__ import annotations

import argparse
import gc
import json
import os
import platform
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List

import pandas as pd
import psutil

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from src.config import (
    EMBEDDING_MODEL_NAME,
    EVAL_DIR,
    INDEX_DIR,
    LLM_LICENSE,
    LLM_MAX_TOKENS,
    LLM_MODEL_NAME,
    LLM_MODEL_PATH,
    LLM_N_CTX,
    LLM_N_THREADS,
    LLM_PARAMS,
    LLM_TEMPERATURE,
    MIN_SIMILARITY_SCORE,
    PDF_PATH,
)
from src.ingest import ingest_pdf, load_chunks
from src.llm import LocalLLM
from src.rag_pipeline import LocalRAGPipeline
from src.retriever import LocalRetriever

RESULTS_DIR = EVAL_DIR / "results"
QUESTIONS_PATH = EVAL_DIR / "questions.json"


def get_system_info() -> Dict[str, object]:
    vm = psutil.virtual_memory()
    pkg_versions = {}
    for pkg in ("llama-cpp-python", "sentence-transformers", "torch", "faiss-cpu", "pymupdf", "rank-bm25", "streamlit"):
        try:
            from importlib.metadata import version as pkg_version
            pkg_versions[pkg] = pkg_version(pkg)
        except Exception:
            pkg_versions[pkg] = "unknown"

    return {
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "os": f"{platform.system()} {platform.release()} ({platform.platform()})",
        "processor": platform.processor(),
        "cpu_count_physical": psutil.cpu_count(logical=False),
        "cpu_count_logical": psutil.cpu_count(logical=True),
        "ram_total_gb": round(vm.total / (1024 ** 3), 2),
        "python_version": platform.python_version(),
        "package_versions": pkg_versions,
        "llm_model": LLM_MODEL_NAME,
        "llm_params": LLM_PARAMS,
        "llm_license": LLM_LICENSE,
        "embedding_model": EMBEDDING_MODEL_NAME,
        "runtime_settings": {
            "n_ctx": LLM_N_CTX,
            "n_threads": LLM_N_THREADS,
            "temperature": LLM_TEMPERATURE,
            "max_tokens": LLM_MAX_TOKENS,
            "min_similarity_score": MIN_SIMILARITY_SCORE,
            "n_gpu_layers": 0,
            "warmed_up": True,
        },
        "memory_method": "Process RSS measured via psutil.Process(os.getpid()).memory_info().rss (MB) before model load, after model load, after retriever load, after warmup, after each query, and peak RSS across run.",
    }


def rss_mb() -> float:
    return psutil.Process(os.getpid()).memory_info().rss / (1024 ** 2)


def run_config(
    name: str,
    chunk_size: int,
    chunk_overlap: int,
    retrieval_mode: str,
    top_k: int,
    questions: List[dict],
    llm: LocalLLM,
    offline: bool = True,
) -> Dict[str, object]:
    print(f"\n=== Running configuration: {name} ===")
    print(f"chunk_size={chunk_size}, overlap={chunk_overlap}, mode={retrieval_mode}, top_k={top_k}")

    tag = f"cs{chunk_size}_ov{chunk_overlap}"
    chunk_file = INDEX_DIR / f"chunks_{tag}.json"
    if chunk_file.exists():
        chunks = load_chunks(chunk_file)
    else:
        _, chunks = ingest_pdf(
            pdf_path=PDF_PATH,
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
            index_dir=INDEX_DIR,
            tag=tag,
        )

    mem_before_retriever = rss_mb()
    retriever = LocalRetriever(
        chunks=chunks,
        embedding_model_name=EMBEDDING_MODEL_NAME,
        index_dir=INDEX_DIR,
        tag=tag,
        offline=offline,
    )
    mem_after_retriever = rss_mb()

    pipeline = LocalRAGPipeline(
        retriever=retriever,
        llm=llm,
        min_similarity_score=MIN_SIMILARITY_SCORE,
    )

    # Warm-up query (excluded from latency averages)
    _ = pipeline.answer("What degree is described in this document?", top_k=top_k, retrieval_mode=retrieval_mode)
    mem_after_warmup = rss_mb()

    rows = []
    peak_rss = mem_after_warmup
    for idx, q in enumerate(questions, start=1):
        resp = pipeline.answer(q["question"], top_k=top_k, retrieval_mode=retrieval_mode)
        cur_rss = rss_mb()
        peak_rss = max(peak_rss, cur_rss)

        top_passage = resp.passages[0] if resp.passages else None
        all_passages = [
            {
                "rank": rc.rank,
                "page_number": rc.chunk.page_number,
                "chunk_id": rc.chunk.chunk_id,
                "dense_score": round(rc.dense_score, 4),
                "bm25_score": round(rc.bm25_score, 4),
                "score": round(rc.score, 4),
                "text": rc.chunk.text,
            }
            for rc in resp.passages
        ]

        rows.append(
            {
                "id": q["id"],
                "difficulty": q["difficulty"],
                "question": q["question"],
                "expected_answer": q["expected_answer"],
                "expected_pages": ",".join(map(str, q["expected_pages"])),
                "key_facts": q["key_facts"],
                "actual_answer": resp.answer,
                "abstained": resp.abstained,
                "cited_pages": ",".join(map(str, resp.cited_pages)),
                "invalid_citations": ",".join(map(str, resp.invalid_citations)),
                "retrieved_pages": ",".join(map(str, resp.retrieved_pages)),
                "top_supporting_page": top_passage.chunk.page_number if top_passage else None,
                "top_supporting_passage": top_passage.chunk.text if top_passage else "",
                "supporting_passages": all_passages,
                "top_dense_score": round(resp.top_dense_score, 4),
                "retrieval_time_s": round(resp.retrieval_time_s, 4),
                "generation_time_s": round(resp.generation_time_s, 4),
                "total_time_s": round(resp.total_time_s, 4),
                "prompt_tokens": resp.prompt_tokens,
                "completion_tokens": resp.completion_tokens,
                "rss_mb": round(cur_rss, 1),
                "warning": resp.warning,
                # Placeholders to be explicitly graded after human/rubric verification
                "answer_correct": None,
                "citation_correct": None,
                "unsupported_claim": None,
                "abstention_quality": None,
                "evaluator_note": "",
            }
        )
        status = "ABSTAIN" if resp.abstained else f"cited={resp.cited_pages}"
        print(
            f"  [{idx:02d}/25] {q['id']} ({q['difficulty']:12s}) "
            f"{resp.total_time_s:5.2f}s | {status} | retr={resp.retrieved_pages} | "
            f"sim={resp.top_dense_score:.3f}"
        )

    avg_total = sum(r["total_time_s"] for r in rows) / len(rows)
    avg_retr = sum(r["retrieval_time_s"] for r in rows) / len(rows)
    avg_gen = sum(r["generation_time_s"] for r in rows) / len(rows)
    avg_rss = sum(r["rss_mb"] for r in rows) / len(rows)

    result = {
        "config_name": name,
        "chunk_size": chunk_size,
        "chunk_overlap": chunk_overlap,
        "retrieval_mode": retrieval_mode,
        "top_k": top_k,
        "num_chunks": len(chunks),
        "memory_mb": {
            "before_retriever": round(mem_before_retriever, 1),
            "after_retriever": round(mem_after_retriever, 1),
            "after_warmup": round(mem_after_warmup, 1),
            "avg_query_rss": round(avg_rss, 1),
            "peak_rss": round(peak_rss, 1),
        },
        "timing_s": {
            "avg_total": round(avg_total, 3),
            "avg_retrieval": round(avg_retr, 4),
            "avg_generation": round(avg_gen, 3),
        },
        "rows": rows,
    }

    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    out_json = RESULTS_DIR / f"raw_{name}.json"
    out_json.write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Saved raw outputs to {out_json}")

    # Release retriever before next run
    del retriever, pipeline
    gc.collect()
    return result


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", choices=["baseline", "improved", "both"], default="both")
    parser.add_argument("--online", action="store_true", help="Allow initial download of embedding model")
    args = parser.parse_args()

    questions = json.loads(QUESTIONS_PATH.read_text(encoding="utf-8"))
    sys_info = get_system_info()
    rss_start = rss_mb()
    print(f"Starting evaluation (initial RSS={rss_start:.1f} MB). Loading local LLM...")
    llm = LocalLLM(model_path=LLM_MODEL_PATH)
    rss_after_llm = rss_mb()
    print(f"Loaded {LLM_MODEL_NAME} (RSS={rss_after_llm:.1f} MB)")
    sys_info["memory_mb_start"] = round(rss_start, 1)
    sys_info["memory_mb_after_llm_load"] = round(rss_after_llm, 1)

    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    (RESULTS_DIR / "system_info.json").write_text(json.dumps(sys_info, indent=2), encoding="utf-8")

    # Controlled single-variable experiment:
    # ONLY retrieval_mode changes: "dense" (baseline) -> "hybrid" (FAISS + BM25 RRF).
    # chunk_size=700, chunk_overlap=120, top_k=4, LLM, prompt, and threshold stay fixed.
    if args.config in ("baseline", "both"):
        run_config(
            name="baseline_dense",
            chunk_size=700,
            chunk_overlap=120,
            retrieval_mode="dense",
            top_k=4,
            questions=questions,
            llm=llm,
            offline=not args.online,
        )

    if args.config in ("improved", "both"):
        run_config(
            name="improved_hybrid",
            chunk_size=700,
            chunk_overlap=120,
            retrieval_mode="hybrid",
            top_k=4,
            questions=questions,
            llm=llm,
            offline=True,
        )


if __name__ == "__main__":
    main()
