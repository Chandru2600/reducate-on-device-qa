"""Local-only vector (FAISS) and hybrid (FAISS + BM25 RRF) retriever."""

from __future__ import annotations

import os
import re
from dataclasses import dataclass
from pathlib import Path
from typing import List, Tuple

import faiss
import numpy as np
from rank_bm25 import BM25Okapi

from src.config import EMBEDDING_MODEL_NAME, INDEX_DIR
from src.ingest import Chunk

# Ensure Hugging Face libraries do not phone home during local inference once cached
os.environ.setdefault("HF_HUB_DISABLE_TELEMETRY", "1")
os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")


@dataclass
class RetrievedChunk:
    chunk: Chunk
    score: float            # Primary ranking score (cosine similarity for dense, RRF for hybrid)
    dense_score: float      # Cosine similarity in [-1, 1] for evidence threshold checks
    bm25_score: float       # Raw BM25 score (0.0 in dense-only mode)
    rank: int


def tokenize(text: str) -> List[str]:
    """Simple alphanumeric tokenizer preserving course codes like ABAI2005L."""
    return re.findall(r"[a-z0-9]+", text.lower())


class LocalRetriever:
    """Runs local sentence-transformer embeddings + FAISS IndexFlatIP + optional BM25."""

    def __init__(
        self,
        chunks: List[Chunk],
        embedding_model_name: str = EMBEDDING_MODEL_NAME,
        index_dir: Path = INDEX_DIR,
        tag: str = "default",
        offline: bool = False,
    ) -> None:
        self.chunks = chunks
        self.embedding_model_name = embedding_model_name
        self.index_dir = index_dir
        self.tag = tag
        self.index_path = index_dir / f"faiss_{tag}.index"
        self.emb_path = index_dir / f"embeddings_{tag}.npy"

        if offline:
            os.environ["HF_HUB_OFFLINE"] = "1"
            os.environ["TRANSFORMERS_OFFLINE"] = "1"

        from sentence_transformers import SentenceTransformer

        self.embedder = SentenceTransformer(
            embedding_model_name,
            device="cpu",
            local_files_only=offline,
        )

        self.embeddings = self._load_or_build_embeddings()
        dim = self.embeddings.shape[1]
        if self.index_path.exists() and len(self.embeddings) == len(self.chunks):
            self.index = faiss.read_index(str(self.index_path))
        else:
            self.index = faiss.IndexFlatIP(dim)
            self.index.add(self.embeddings)
            self.index_dir.mkdir(parents=True, exist_ok=True)
            faiss.write_index(self.index, str(self.index_path))

        # Build lightweight in-memory BM25 index for hybrid retrieval mode
        self._tokenized_corpus = [tokenize(c.text) for c in self.chunks]
        self.bm25 = BM25Okapi(self._tokenized_corpus)

    def _load_or_build_embeddings(self) -> np.ndarray:
        if self.emb_path.exists():
            arr = np.load(self.emb_path)
            if arr.shape[0] == len(self.chunks):
                return arr.astype("float32")

        texts = [f"[Page {c.page_number}] {c.text}" for c in self.chunks]
        embs = self.embedder.encode(
            texts,
            batch_size=64,
            show_progress_bar=False,
            normalize_embeddings=True,
        )
        embs = np.asarray(embs, dtype="float32")
        self.index_dir.mkdir(parents=True, exist_ok=True)
        np.save(self.emb_path, embs)
        return embs

    def _dense_search(self, query: str, top_k: int) -> Tuple[np.ndarray, np.ndarray]:
        q_emb = self.embedder.encode(
            [query],
            normalize_embeddings=True,
            show_progress_bar=False,
        )
        q_emb = np.asarray(q_emb, dtype="float32")
        k = min(top_k, len(self.chunks))
        scores, indices = self.index.search(q_emb, k)
        return scores[0], indices[0]

    def retrieve(
        self,
        query: str,
        top_k: int = 4,
        mode: str = "dense",
        rrf_k: int = 60,
    ) -> List[RetrievedChunk]:
        """Retrieve top_k chunks using either 'dense' (FAISS) or 'hybrid' (FAISS+BM25 RRF)."""
        query = query.strip()
        if not query or not self.chunks:
            return []

        if mode == "dense":
            scores, indices = self._dense_search(query, top_k)
            results: List[RetrievedChunk] = []
            for rank, (idx, score) in enumerate(zip(indices, scores), start=1):
                if idx < 0:
                    continue
                results.append(
                    RetrievedChunk(
                        chunk=self.chunks[int(idx)],
                        score=float(score),
                        dense_score=float(score),
                        bm25_score=0.0,
                        rank=rank,
                    )
                )
            return results

        if mode == "hybrid":
            candidate_k = min(max(top_k * 5, 20), len(self.chunks))
            d_scores, d_indices = self._dense_search(query, candidate_k)
            dense_score_map = {
                int(idx): float(sc) for idx, sc in zip(d_indices, d_scores) if idx >= 0
            }
            dense_rank_map = {
                int(idx): r for r, idx in enumerate(d_indices, start=1) if idx >= 0
            }

            q_tokens = tokenize(query)
            bm25_all = self.bm25.get_scores(q_tokens) if q_tokens else np.zeros(len(self.chunks))
            bm25_order = np.argsort(bm25_all)[::-1][:candidate_k]
            bm25_rank_map = {int(idx): r for r, idx in enumerate(bm25_order, start=1)}

            # Reciprocal Rank Fusion (RRF) over the union of dense and BM25 candidates
            candidates = set(dense_rank_map.keys()) | set(bm25_rank_map.keys())
            fused = []
            for idx in candidates:
                rrf = 0.0
                if idx in dense_rank_map:
                    rrf += 1.0 / (rrf_k + dense_rank_map[idx])
                if idx in bm25_rank_map:
                    rrf += 1.0 / (rrf_k + bm25_rank_map[idx])
                d_sc = dense_score_map.get(idx, float(self.embeddings[idx] @ self._query_vec(query)))
                fused.append((idx, rrf, d_sc, float(bm25_all[idx])))

            fused.sort(key=lambda x: x[1], reverse=True)
            results = []
            for rank, (idx, rrf, d_sc, b_sc) in enumerate(fused[:top_k], start=1):
                results.append(
                    RetrievedChunk(
                        chunk=self.chunks[idx],
                        score=rrf,
                        dense_score=d_sc,
                        bm25_score=b_sc,
                        rank=rank,
                    )
                )
            return results

        raise ValueError(f"Unsupported retrieval mode: {mode!r}. Use 'dense' or 'hybrid'.")

    def _query_vec(self, query: str) -> np.ndarray:
        vec = self.embedder.encode([query], normalize_embeddings=True, show_progress_bar=False)
        return np.asarray(vec[0], dtype="float32")
