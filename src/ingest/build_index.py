"""
build_index.py – Full ingestion pipeline: parse → chunk → embed → index.

Usage:
    python -m src.ingest.build_index          # run full pipeline
    python -m src.ingest.build_index --skip-parse  # skip parsing, rebuild from chunks
"""
from __future__ import annotations

import argparse
import json
import sys
import numpy as np
import faiss
import jsonlines
from pathlib import Path
from tqdm import tqdm

from src.config import (
    CHUNKS_PATH, INDEX_DIR, EMBEDDING_MODEL,
)


def load_chunks() -> list[dict]:
    """Load all chunks from chunks.jsonl."""
    if not CHUNKS_PATH.exists():
        print(f"ERROR: {CHUNKS_PATH} not found. Run chunk.py first.")
        sys.exit(1)

    chunks = []
    with jsonlines.open(CHUNKS_PATH) as reader:
        for obj in reader:
            chunks.append(obj)
    return chunks


def build_embeddings(chunks: list[dict]) -> np.ndarray:
    """Compute embeddings for all chunk texts."""
    from sentence_transformers import SentenceTransformer

    print(f"Loading embedding model: {EMBEDDING_MODEL}")
    model = SentenceTransformer(EMBEDDING_MODEL)

    texts = [c["text"] for c in chunks]
    print(f"Embedding {len(texts)} chunks...")
    embeddings = model.encode(
        texts,
        show_progress_bar=True,
        batch_size=32,
        normalize_embeddings=True,
    )
    return np.array(embeddings, dtype=np.float32)


def build_faiss_index(embeddings: np.ndarray) -> faiss.Index:
    """Build a FAISS index (Inner Product for normalized vectors = cosine)."""
    dim = embeddings.shape[1]
    index = faiss.IndexFlatIP(dim)  # cosine similarity with normalized vectors
    index.add(embeddings)
    print(f"FAISS index built: {index.ntotal} vectors, dim={dim}")
    return index


def save_index(index: faiss.Index, chunks: list[dict]):
    """Save FAISS index and chunk metadata to disk."""
    INDEX_DIR.mkdir(parents=True, exist_ok=True)

    faiss_path = INDEX_DIR / "faiss.index"
    meta_path = INDEX_DIR / "chunk_metadata.json"

    faiss.write_index(index, str(faiss_path))
    print(f"FAISS index saved to {faiss_path}")

    # Save metadata (everything except the embedding)
    metadata = []
    for c in chunks:
        metadata.append({
            "chunk_id": c["chunk_id"],
            "source_id": c["source_id"],
            "locator": c["locator"],
            "token_estimate": c.get("token_estimate", 0),
            "text": c["text"],
        })

    with open(meta_path, "w", encoding="utf-8") as f:
        json.dump(metadata, f, ensure_ascii=False, indent=2)
    print(f"Chunk metadata saved to {meta_path} ({len(metadata)} entries)")


def run_full_pipeline(skip_parse: bool = False):
    """Run the complete ingestion pipeline."""
    if not skip_parse:
        print("=" * 60)
        print("STEP 1: Parsing raw sources")
        print("=" * 60)
        from src.ingest.parse import parse_all_sources
        parse_all_sources()

        print()
        print("=" * 60)
        print("STEP 2: Chunking parsed sources")
        print("=" * 60)
        from src.ingest.chunk import chunk_all_sources
        chunk_all_sources()

    print()
    print("=" * 60)
    print("STEP 3: Building embeddings and FAISS index")
    print("=" * 60)
    chunks = load_chunks()
    if not chunks:
        print("No chunks found. Aborting.")
        return

    embeddings = build_embeddings(chunks)
    index = build_faiss_index(embeddings)
    save_index(index, chunks)

    print()
    print("=" * 60)
    print("Pipeline complete!")
    print(f"  Sources parsed: see data/processed/sources/")
    print(f"  Chunks: {len(chunks)} in {CHUNKS_PATH}")
    print(f"  Index: {INDEX_DIR}/faiss.index")
    print("=" * 60)


def main():
    parser = argparse.ArgumentParser(description="Build ingestion index")
    parser.add_argument("--skip-parse", action="store_true",
                        help="Skip parsing/chunking, rebuild index from existing chunks")
    args = parser.parse_args()
    run_full_pipeline(skip_parse=args.skip_parse)


if __name__ == "__main__":
    main()
