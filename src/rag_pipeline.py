"""End-to-end grounded RAG pipeline with strict citation checking and abstention."""

from __future__ import annotations

import re
import time
from dataclasses import dataclass, field
from typing import List

from src.config import ABSTENTION_MESSAGE, MIN_SIMILARITY_SCORE
from src.llm import LocalLLM
from src.retriever import LocalRetriever, RetrievedChunk

SYSTEM_PROMPT = """You are a strict, honest document question-answering assistant.
Answer the user's question using ONLY the provided document excerpts below.
Rules:
1. If the answer is NOT explicitly supported by the provided excerpts, reply with EXACTLY:
   "I could not find this in the document."
2. Do NOT use outside knowledge, guess, or invent facts, numbers, course codes, fees, dates, or names.
3. Cite ONLY page numbers that appear in the provided excerpts, formatted like [Page X].
4. Keep your answer concise, factual, and easy to verify (2-5 sentences or a brief bullet list)."""


def extract_cited_pages(answer_text: str) -> List[int]:
    """Parse [Page X] or Page X citations from the model answer."""
    matches = re.findall(r"\[?\b[Pp]ages?\s+(\d{1,4})\b\]?", answer_text)
    seen = set()
    ordered: List[int] = []
    for m in matches:
        p = int(m)
        if p not in seen:
            seen.add(p)
            ordered.append(p)
    return ordered


def is_abstention_text(answer_text: str) -> bool:
    """Detect whether the model declined to answer due to missing evidence."""
    low = answer_text.lower()
    phrases = [
        "i could not find this in the document",
        "could not find this in the document",
        "not found in the document",
        "not mentioned in the provided excerpts",
        "does not contain",
        "do not contain",
        "no information about",
        "not provided in the excerpts",
        "cannot answer based on",
    ]
    return any(p in low for p in phrases)


@dataclass
class RAGResponse:
    question: str
    answer: str
    abstained: bool
    cited_pages: List[int]            # Validated against retrieved pages only
    invalid_citations: List[int]      # Any page numbers the LLM fabricated
    retrieved_pages: List[int]        # Unique pages retrieved, in rank order
    passages: List[RetrievedChunk] = field(default_factory=list)
    retrieval_time_s: float = 0.0
    generation_time_s: float = 0.0
    total_time_s: float = 0.0
    top_dense_score: float = 0.0
    prompt_tokens: int = 0
    completion_tokens: int = 0
    warning: str = ""


class LocalRAGPipeline:
    """Combines LocalRetriever and LocalLLM with page-citation safeguards."""

    def __init__(
        self,
        retriever: LocalRetriever,
        llm: LocalLLM | None,
        min_similarity_score: float = MIN_SIMILARITY_SCORE,
    ) -> None:
        self.retriever = retriever
        self.llm = llm
        self.min_similarity_score = min_similarity_score

    def _build_user_prompt(self, question: str, passages: List[RetrievedChunk]) -> str:
        blocks = []
        for i, rc in enumerate(passages, start=1):
            blocks.append(
                f"--- EXCERPT {i} (Page {rc.chunk.page_number}) ---\n{rc.chunk.text}"
            )
        context = "\n\n".join(blocks)
        return (
            f"DOCUMENT EXCERPTS:\n{context}\n\n"
            f"QUESTION: {question}\n\n"
            "Remember: answer ONLY from the excerpts above and cite [Page X]. "
            'If unsupported, reply exactly: "I could not find this in the document."'
        )

    def answer(
        self,
        question: str,
        top_k: int = 4,
        retrieval_mode: str = "dense",
    ) -> RAGResponse:
        t0 = time.perf_counter()
        q = (question or "").strip()

        if not q:
            return RAGResponse(
                question="",
                answer="Please enter a question about the document.",
                abstained=True,
                cited_pages=[],
                invalid_citations=[],
                retrieved_pages=[],
                warning="Empty input.",
            )

        if len(q) > 1000:
            q = q[:1000]
            length_warning = "Question truncated to 1,000 characters to stay within local context budget."
        else:
            length_warning = ""

        # Step 1: Retrieve relevant passages locally
        tr0 = time.perf_counter()
        passages = self.retriever.retrieve(q, top_k=top_k, mode=retrieval_mode)
        retrieval_time = time.perf_counter() - tr0

        retrieved_pages: List[int] = []
        for rc in passages:
            if rc.chunk.page_number not in retrieved_pages:
                retrieved_pages.append(rc.chunk.page_number)

        top_dense = max((rc.dense_score for rc in passages), default=0.0)

        # Safeguard: if retrieval confidence is too weak, abstain without hallucinating
        if not passages or top_dense < self.min_similarity_score:
            total_time = time.perf_counter() - t0
            return RAGResponse(
                question=q,
                answer=ABSTENTION_MESSAGE,
                abstained=True,
                cited_pages=[],
                invalid_citations=[],
                retrieved_pages=retrieved_pages,
                passages=passages,
                retrieval_time_s=retrieval_time,
                generation_time_s=0.0,
                total_time_s=total_time,
                top_dense_score=top_dense,
                warning=(
                    length_warning
                    + f" Weak retrieval evidence (top cosine similarity {top_dense:.3f} "
                    f"< threshold {self.min_similarity_score:.2f})."
                ).strip(),
            )

        if self.llm is None:
            total_time = time.perf_counter() - t0
            return RAGResponse(
                question=q,
                answer="Local language model is not loaded. Showing retrieved passages only.",
                abstained=True,
                cited_pages=[],
                invalid_citations=[],
                retrieved_pages=retrieved_pages,
                passages=passages,
                retrieval_time_s=retrieval_time,
                generation_time_s=0.0,
                total_time_s=total_time,
                top_dense_score=top_dense,
                warning="Model unavailable.",
            )

        # Step 2: Generate grounded answer using local SLM
        user_prompt = self._build_user_prompt(q, passages)
        tg0 = time.perf_counter()
        gen = self.llm.generate(SYSTEM_PROMPT, user_prompt)
        generation_time = time.perf_counter() - tg0
        raw_answer = str(gen["text"]).strip()

        abstained = is_abstention_text(raw_answer)
        raw_citations = extract_cited_pages(raw_answer)
        retrieved_set = set(retrieved_pages)

        # Safeguard: strip/flag any fabricated page numbers not in retrieved passages
        valid_citations = [p for p in raw_citations if p in retrieved_set]
        invalid_citations = [p for p in raw_citations if p not in retrieved_set]

        warning_parts = [w for w in [length_warning] if w]
        if invalid_citations:
            warning_parts.append(
                f"Removed unretrieved page citation(s) produced by the model: {invalid_citations}. "
                "Only retrieved pages are listed as verified citations."
            )

        if not abstained and not valid_citations and retrieved_pages:
            # Do not fabricate a page claim inside prose; report retrieved pages transparently
            warning_parts.append(
                "Model did not include an inline [Page X] citation; check retrieved source passages below."
            )

        final_answer = ABSTENTION_MESSAGE if abstained else raw_answer
        if abstained:
            valid_citations = []

        total_time = time.perf_counter() - t0
        return RAGResponse(
            question=q,
            answer=final_answer,
            abstained=abstained,
            cited_pages=valid_citations,
            invalid_citations=invalid_citations,
            retrieved_pages=retrieved_pages,
            passages=passages,
            retrieval_time_s=retrieval_time,
            generation_time_s=generation_time,
            total_time_s=total_time,
            top_dense_score=top_dense,
            prompt_tokens=int(gen["prompt_tokens"]),
            completion_tokens=int(gen["completion_tokens"]),
            warning=" ".join(warning_parts),
        )
