.PHONY: install index eval eval-baseline summarize clean all

# Use python3 by default; override with: make eval PYTHON=python
PYTHON ?= python3
PIP ?= pip3

# Install dependencies
install:
	$(PIP) install -r requirements.txt

# Build index: parse → chunk → embed → FAISS
index:
	$(PYTHON) -m src.ingest.build_index

# Run full evaluation with reranking (enhancement)
eval:
	$(PYTHON) -m src.eval.run_eval

# Run baseline evaluation without reranking
eval-baseline:
	$(PYTHON) -m src.eval.run_eval --no-rerank

# Generate summary tables and failure report
summarize:
	$(PYTHON) -m src.eval.summarize

# Clean generated artifacts (keeps raw data)
clean:
	rm -rf data/processed/sources/*.json
	rm -f data/processed/chunks.jsonl
	rm -rf data/index/*
	rm -f logs/*.jsonl
	rm -f outputs/*.json outputs/*.csv outputs/*.md

# Full pipeline: index + eval + summarize
all: index eval summarize
