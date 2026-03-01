"""
chunk.py – Section-aware / clause-aware chunking.

Strategies:
  - Papers: split by detected section headings, then by paragraph/token limit.
  - Contracts: split by Section/Article/Clause boundaries.
  - Court orders: split by roman-numeral sections or paragraph breaks.

Each chunk has:
  - chunk_id: "{source_id}_chunk_{seq:04d}"
  - source_id
  - text
  - locator: {"page": int, "section": str, "para": int}
  - char_offset: (start, end) within the full source text
  - token_estimate: rough token count
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Generator

from src.config import (
    SOURCES_DIR, CHUNKS_PATH, MANIFEST_PATH,
    CHUNK_SIZE, CHUNK_OVERLAP, MIN_CHUNK_SIZE,
)


def estimate_tokens(text: str) -> int:
    """Rough token estimate: ~4 chars per token for English."""
    return max(1, len(text) // 4)


def split_into_paragraphs(text: str) -> list[str]:
    """Split text on blank lines or double newlines."""
    paras = re.split(r"\n\s*\n", text)
    return [p.strip() for p in paras if p.strip()]


def split_long_text(
    text: str,
    max_tokens: int = CHUNK_SIZE,
    overlap_tokens: int = CHUNK_OVERLAP,
) -> list[str]:
    """Force-split text that exceeds max_tokens by sentence boundaries."""
    if estimate_tokens(text) <= max_tokens:
        return [text]

    # Split into sentences
    sentences = re.split(r"(?<=[.!?])\s+", text)
    if len(sentences) <= 1:
        # No sentence boundaries found; split by character count
        char_limit = max_tokens * 4  # reverse of estimate_tokens
        overlap_chars = overlap_tokens * 4
        parts = []
        start = 0
        while start < len(text):
            end = min(start + char_limit, len(text))
            parts.append(text[start:end].strip())
            start = end - overlap_chars if end < len(text) else end
        return [p for p in parts if p]

    chunks = []
    current_sentences = []
    current_tokens = 0

    for sent in sentences:
        sent_tokens = estimate_tokens(sent)

        if current_tokens + sent_tokens > max_tokens and current_sentences:
            chunks.append(" ".join(current_sentences))

            # Overlap: keep last sentence(s) up to overlap_tokens
            overlap_sents = []
            overlap_tok = 0
            for s in reversed(current_sentences):
                s_tok = estimate_tokens(s)
                if overlap_tok + s_tok > overlap_tokens:
                    break
                overlap_sents.insert(0, s)
                overlap_tok += s_tok
            current_sentences = overlap_sents
            current_tokens = overlap_tok

        current_sentences.append(sent)
        current_tokens += sent_tokens

    if current_sentences:
        chunks.append(" ".join(current_sentences))

    return [c for c in chunks if c.strip()]


def merge_small_paragraphs(
    paragraphs: list[str],
    max_tokens: int = CHUNK_SIZE,
    overlap_tokens: int = CHUNK_OVERLAP,
) -> list[str]:
    """Merge consecutive paragraphs into chunks up to max_tokens.
    Paragraphs exceeding max_tokens are force-split by sentence."""
    # First: force-split any single paragraph that exceeds max_tokens
    expanded = []
    for para in paragraphs:
        if estimate_tokens(para) > max_tokens:
            expanded.extend(split_long_text(para, max_tokens, overlap_tokens))
        else:
            expanded.append(para)

    chunks = []
    current = []
    current_tokens = 0

    for para in expanded:
        para_tokens = estimate_tokens(para)

        if current_tokens + para_tokens > max_tokens and current:
            chunks.append("\n\n".join(current))

            # Keep last paragraph for overlap
            if overlap_tokens > 0 and current:
                last = current[-1]
                if estimate_tokens(last) <= overlap_tokens:
                    current = [last]
                    current_tokens = estimate_tokens(last)
                else:
                    current = []
                    current_tokens = 0
            else:
                current = []
                current_tokens = 0

        current.append(para)
        current_tokens += para_tokens

    if current:
        chunks.append("\n\n".join(current))

    return chunks


def chunk_by_sections(pages: list[dict], source_type: str) -> list[dict]:
    """Split pages into section-aware segments, then chunk within each."""
    # Build a list of (section_name, text_block, page_num)
    segments = []
    current_section = "Preamble"
    current_text = []
    current_page = 1

    for page in pages:
        page_num = page["page_num"]
        lines = page["text"].split("\n")

        for line in lines:
            from src.ingest.parse import detect_section
            heading = detect_section(line, source_type)
            if heading:
                # Flush current segment
                if current_text:
                    segments.append({
                        "section": current_section,
                        "text": "\n".join(current_text),
                        "page": current_page,
                    })
                current_section = heading
                current_text = []
                current_page = page_num
            else:
                if not current_text:
                    current_page = page_num
                current_text.append(line)

    # Flush last segment
    if current_text:
        segments.append({
            "section": current_section,
            "text": "\n".join(current_text),
            "page": current_page,
        })

    # Now chunk each segment by paragraph + token limit
    raw_chunks = []
    for seg in segments:
        paragraphs = split_into_paragraphs(seg["text"])
        if not paragraphs:
            continue

        merged = merge_small_paragraphs(paragraphs)
        for i, chunk_text in enumerate(merged):
            if estimate_tokens(chunk_text) < MIN_CHUNK_SIZE // 4:
                continue
            raw_chunks.append({
                "text": chunk_text,
                "section": seg["section"],
                "page": seg["page"],
                "para": i,
            })

    return raw_chunks


def chunk_source(source_path: Path) -> Generator[dict, None, None]:
    """Chunk a single parsed source JSON into chunk dicts."""
    with open(source_path, encoding="utf-8") as f:
        doc = json.load(f)

    source_id = doc["source_id"]
    source_type = doc.get("source_type", "paper")
    pages = doc.get("pages", [])

    if not pages:
        return

    raw_chunks = chunk_by_sections(pages, source_type)

    # Build full text for offset calculation
    full_text = "\n\n".join(p["text"] for p in pages)

    seq = 0
    for rc in raw_chunks:
        chunk_id = f"{source_id}_chunk_{seq:04d}"

        # Find character offset in full text
        start = full_text.find(rc["text"][:80])
        end = start + len(rc["text"]) if start >= 0 else -1

        yield {
            "chunk_id": chunk_id,
            "source_id": source_id,
            "text": rc["text"],
            "locator": {
                "page": rc["page"],
                "section": rc["section"],
                "para": rc["para"],
            },
            "char_offset": [start, end],
            "token_estimate": estimate_tokens(rc["text"]),
        }
        seq += 1


def chunk_all_sources():
    """Chunk every parsed source and write to chunks.jsonl."""
    import csv
    import jsonlines

    if not MANIFEST_PATH.exists():
        print(f"ERROR: Manifest not found at {MANIFEST_PATH}")
        return

    # Collect all parsed source files
    source_files = sorted(SOURCES_DIR.glob("*.json"))
    if not source_files:
        print("No parsed sources found. Run parse.py first.")
        return

    total_chunks = 0
    all_chunks = []

    for sf in source_files:
        chunks = list(chunk_source(sf))
        all_chunks.extend(chunks)
        print(f"  {sf.stem}: {len(chunks)} chunks")
        total_chunks += len(chunks)

    # Write chunks.jsonl
    with jsonlines.open(CHUNKS_PATH, mode="w") as writer:
        for c in all_chunks:
            writer.write(c)

    print(f"\nTotal: {total_chunks} chunks written to {CHUNKS_PATH}")


if __name__ == "__main__":
    chunk_all_sources()
