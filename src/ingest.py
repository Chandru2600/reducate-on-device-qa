"""PDF text extraction, page-aware chunking, and local artifact persistence."""

from __future__ import annotations

import argparse
import json
import re
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import List

import pymupdf

from src.config import (
    DEFAULT_CHUNK_OVERLAP,
    DEFAULT_CHUNK_SIZE,
    INDEX_DIR,
    PDF_PATH,
)


@dataclass
class PageText:
    page_number: int  # 1-indexed PDF page number
    text: str


@dataclass
class Chunk:
    chunk_id: int
    page_number: int  # 1-indexed PDF page number
    text: str
    char_start: int
    char_end: int
    source_file: str


def clean_text(raw: str) -> str:
    """Normalize PDF whitespace while preserving table/line readability."""
    text = raw.replace("\x00", " ").replace("\u00a0", " ")
    # Collapse runs of spaces/tabs on each line
    lines = [re.sub(r"[ \t]+", " ", line).strip() for line in text.splitlines()]
    # Remove excessive blank lines
    cleaned_lines: List[str] = []
    blank_run = 0
    for line in lines:
        if not line:
            blank_run += 1
            if blank_run <= 1:
                cleaned_lines.append("")
        else:
            blank_run = 0
            cleaned_lines.append(line)
    return "\n".join(cleaned_lines).strip()


def extract_pdf_pages(pdf_path: Path = PDF_PATH) -> List[PageText]:
    """Extract text from each page of the PDF, keeping 1-indexed page numbers."""
    if not pdf_path.exists():
        raise FileNotFoundError(f"PDF not found at: {pdf_path}")

    doc = pymupdf.open(str(pdf_path))
    pages: List[PageText] = []
    try:
        for idx, page in enumerate(doc):
            raw = page.get_text("text")
            pages.append(PageText(page_number=idx + 1, text=clean_text(raw)))
    finally:
        doc.close()
    return pages


def chunk_pages(
    pages: List[PageText],
    source_file: str,
    chunk_size: int = DEFAULT_CHUNK_SIZE,
    chunk_overlap: int = DEFAULT_CHUNK_OVERLAP,
) -> List[Chunk]:
    """Split each page independently into overlapping chunks.

    Chunking per page guarantees every chunk maps to a single exact PDF page
    number, preventing cross-page citation drift.
    """
    if chunk_size <= 0:
        raise ValueError("chunk_size must be positive")
    if chunk_overlap < 0 or chunk_overlap >= chunk_size:
        raise ValueError("chunk_overlap must be >= 0 and < chunk_size")

    chunks: List[Chunk] = []
    cid = 0
    step = chunk_size - chunk_overlap

    for page in pages:
        text = page.text
        if not text:
            continue

        start = 0
        text_len = len(text)
        while start < text_len:
            end = min(start + chunk_size, text_len)
            # Prefer snapping to a line or word boundary near the end
            if end < text_len:
                newline_pos = text.rfind("\n", start + int(chunk_size * 0.6), end)
                space_pos = text.rfind(" ", start + int(chunk_size * 0.7), end)
                if newline_pos != -1:
                    end = newline_pos
                elif space_pos != -1:
                    end = space_pos

            snippet = text[start:end].strip()
            if len(snippet) >= 40:
                chunks.append(
                    Chunk(
                        chunk_id=cid,
                        page_number=page.page_number,
                        text=snippet,
                        char_start=start,
                        char_end=end,
                        source_file=source_file,
                    )
                )
                cid += 1

            if end >= text_len:
                break
            next_start = max(start + 1, end - chunk_overlap)
            # Avoid getting stuck on very tiny trailing windows
            if next_start <= start:
                next_start = start + step
            start = next_start

    return chunks


def save_chunks(chunks: List[Chunk], output_path: Path) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8") as f:
        json.dump([asdict(c) for c in chunks], f, ensure_ascii=False, indent=2)


def load_chunks(input_path: Path) -> List[Chunk]:
    with input_path.open("r", encoding="utf-8") as f:
        data = json.load(f)
    return [Chunk(**row) for row in data]


def ingest_pdf(
    pdf_path: Path = PDF_PATH,
    chunk_size: int = DEFAULT_CHUNK_SIZE,
    chunk_overlap: int = DEFAULT_CHUNK_OVERLAP,
    index_dir: Path = INDEX_DIR,
    tag: str = "default",
) -> tuple[List[PageText], List[Chunk]]:
    """Extract PDF text, chunk with page metadata, and save chunk JSON locally."""
    pages = extract_pdf_pages(pdf_path)
    chunks = chunk_pages(
        pages=pages,
        source_file=pdf_path.name,
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
    )
    out_file = index_dir / f"chunks_{tag}.json"
    save_chunks(chunks, out_file)
    return pages, chunks


def main() -> None:
    parser = argparse.ArgumentParser(description="Extract and chunk the local PDF.")
    parser.add_argument("--pdf", type=Path, default=PDF_PATH)
    parser.add_argument("--chunk-size", type=int, default=DEFAULT_CHUNK_SIZE)
    parser.add_argument("--chunk-overlap", type=int, default=DEFAULT_CHUNK_OVERLAP)
    parser.add_argument("--tag", type=str, default="default")
    args = parser.parse_args()

    pages, chunks = ingest_pdf(
        pdf_path=args.pdf,
        chunk_size=args.chunk_size,
        chunk_overlap=args.chunk_overlap,
        tag=args.tag,
    )
    non_empty = sum(1 for p in pages if len(p.text) > 50)
    print(
        f"Ingested {args.pdf.name}: {len(pages)} pages ({non_empty} non-empty), "
        f"{len(chunks)} chunks saved to {INDEX_DIR / f'chunks_{args.tag}.json'} "
        f"(chunk_size={args.chunk_size}, overlap={args.chunk_overlap})"
    )


if __name__ == "__main__":
    main()
