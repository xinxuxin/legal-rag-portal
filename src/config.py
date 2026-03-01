"""
Central configuration for the PRP Phase 2 pipeline.
All paths, model names, and hyperparameters live here.
"""

import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

# ── Paths ────────────────────────────────────────────────────────────────
PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_ROOT / "data"
RAW_DIR = DATA_DIR / "raw"
PROCESSED_DIR = DATA_DIR / "processed"
SOURCES_DIR = PROCESSED_DIR / "sources"
INDEX_DIR = DATA_DIR / "index"
MANIFEST_PATH = DATA_DIR / "data_manifest.csv"
CHUNKS_PATH = PROCESSED_DIR / "chunks.jsonl"

LOGS_DIR = PROJECT_ROOT / "logs"
OUTPUTS_DIR = PROJECT_ROOT / "outputs"
EVAL_DIR = PROJECT_ROOT / "src" / "eval"
QUERIES_PATH = EVAL_DIR / "queries.jsonl"

# ── API keys (loaded from .env) ─────────────────────────────────────────
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY", "")

# ── Model settings ───────────────────────────────────────────────────────
GENERATION_MODEL = os.getenv("GENERATION_MODEL", "gpt-4o")
EMBEDDING_MODEL = "all-MiniLM-L6-v2"  # sentence-transformers model
RERANK_MODEL = "cross-encoder/ms-marco-MiniLM-L-6-v2"

# ── Chunking parameters ─────────────────────────────────────────────────
CHUNK_SIZE = 512          # target tokens per chunk
CHUNK_OVERLAP = 64        # overlap tokens between consecutive chunks
MIN_CHUNK_SIZE = 100      # discard chunks shorter than this

# ── Retrieval parameters ─────────────────────────────────────────────────
RETRIEVAL_TOP_K = 20      # initial retrieval pool
RERANK_TOP_K = 5          # final chunks after reranking
BM25_WEIGHT = 0.3         # weight for BM25 in hybrid retrieval
VECTOR_WEIGHT = 0.7       # weight for vector similarity

# ── Generation parameters ────────────────────────────────────────────────
MAX_CONTEXT_CHUNKS = 5    # max chunks fed into the generation prompt
TEMPERATURE = 0.1         # low temperature for factual answers
MAX_TOKENS = 2048

# ── Phase 3: Thread and artifact storage ───────────────────────────────
THREADS_DIR = LOGS_DIR / "threads"
ARTIFACTS_DIR = OUTPUTS_DIR / "artifacts"

# ── Ensure directories exist ────────────────────────────────────────────
for d in [RAW_DIR, PROCESSED_DIR, SOURCES_DIR, INDEX_DIR, LOGS_DIR, OUTPUTS_DIR, THREADS_DIR, ARTIFACTS_DIR]:
    d.mkdir(parents=True, exist_ok=True)
