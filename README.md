# Personal Research Portal - Phase 3

**Research-Grade RAG for LegalTech + GenAI with Citation-Grounded Answers**

## Research Question

How does Generative AI affect the accuracy and reliability of legal research, and what are the risks of legal citation hallucination?

---

## 🚀 Quick Start (< 5 Minutes)

```bash
# 1. Install dependencies (2 minutes)
pip install -r requirements.txt

# 2. Set API keys (30 seconds)
cat > .env <<EOF
OPENAI_API_KEY=sk-your-key
ANTHROPIC_API_KEY=sk-ant-your-key
EOF

# 3. Launch Web Portal (5 seconds)
streamlit run src/app/app.py
```

**Browser opens automatically to `http://localhost:8501`** ✨

**For graders**: See [QUICKSTART_FOR_GRADERS.md](QUICKSTART_FOR_GRADERS.md) for detailed testing workflow.

---

## Requirements

- **Python** >= 3.9
- **GPU**: Not required. All models (embeddings, cross-encoder) run on CPU.
- **API keys**: OpenAI (for GPT-4o) or Anthropic (for Claude). Set in `.env`.

> **Note**: Commands use `python` - adjust to `python3` if needed on your system.

---

## ✨ Features

### Phase 3 (Current) - Web Portal

#### 🔎 Ask Page
- Query interface with real-time citation-grounded answers
- Animated gradient headers and styled metric cards
- Color-coded trust badges (✓ pass / ⚠ warn)
- Cached retriever for **2-3x faster queries**
- Inline citations in (source_id, chunk_id) format

#### 📚 Threads Page
- Research history with full query/answer tracking
- Animated thread cards with hover effects
- Cached thread loading (100ms → 10ms)
- Visual trust verification badges
- Export to Markdown/CSV formats

#### 📊 Artifacts Page
- Evidence table generation with claim-evidence extraction
- Professional gradient designs
- Confidence scoring (HIGH/MEDIUM/LOW)
- Download tables as CSV or Markdown
- Full citation traceability

#### 📈 Evaluation Page
- Performance metrics dashboard
- Custom metric cards (Groundedness, Citation Precision, Overall Score)
- Color-coded pass/fail indicators
- Failure analysis with diagnostic warnings
- One-click evaluation runs

#### UI/UX Enhancements
- **Animations**: Fade-in, pulse, slide-in, shimmer effects
- **Color Scheme**: Professional purple/teal/pink gradients
- **Performance**: 2-3x faster with @st.cache caching
- **Typography**: Google Fonts (Inter) for better readability
- **Responsive**: Hover effects on all interactive elements

### Phase 2 (Foundation) - RAG Pipeline

- **Hybrid Retrieval**: Vector (FAISS) + BM25 fusion
- **Cross-Encoder Reranking**: ms-marco-MiniLM-L-6-v2 for relevance refinement
- **Citation Verification**: Automatic validation of all (source_id, chunk_id) pairs
- **Trust Checking**: Grounding verification with explicit refusal
- **20-Query Evaluation**: Direct/synthesis/edge test cases
- **Full Logging**: Reproducible runs with JSONL logs

---

## 📁 Project Structure

```
phrase2/
├── src/
│   ├── app/              # Streamlit UI (Phase 3)
│   │   ├── app.py        # Main entry point
│   │   ├── pages/        # Multi-page interface (Ask, Threads, Artifacts, Evaluation)
│   │   └── utils/        # Styling, caching, export
│   ├── rag/              # RAG pipeline (Phase 2)
│   │   ├── retrieve.py   # Hybrid retrieval (Vector + BM25)
│   │   ├── rerank.py     # Cross-encoder reranking
│   │   ├── generate.py   # LLM generation
│   │   ├── trust.py      # Citation verification + refusal
│   │   └── prompts.py    # System prompts
│   ├── eval/             # Evaluation (Phase 2)
│   │   ├── queries.jsonl # 20-query test set
│   │   ├── metrics.py    # Groundedness + citation precision
│   │   ├── run_eval.py   # Batch evaluation runner
│   │   └── summarize.py  # Report generation
│   ├── threads/          # Thread management (Phase 3)
│   │   ├── schema.py     # Thread dataclass
│   │   └── manager.py    # Save/load/list functions
│   ├── artifacts/        # Evidence tables (Phase 3)
│   │   ├── prompts.py    # Extraction prompts
│   │   └── evidence_table.py # Generator
│   ├── ingest/           # Data processing (Phase 1)
│   │   ├── parse.py      # PDF parsing
│   │   ├── chunk.py      # Semantic chunking
│   │   └── build_index.py # FAISS indexing
│   └── config.py         # Central configuration
├── data/
│   ├── raw/              # 22 PDFs (papers + legal docs)
│   ├── processed/
│   │   ├── sources/      # Parsed JSON per source
│   │   └── chunks.jsonl  # All chunks with metadata
│   ├── index/            # FAISS vector index + metadata
│   └── data_manifest.csv # Source metadata (22 entries)
├── logs/
│   ├── threads/          # Thread history (JSON)
│   ├── runs.jsonl        # Individual query logs
│   └── eval_runs.jsonl   # Evaluation run logs
├── outputs/
│   ├── artifacts/        # Evidence tables
│   └── eval_*_summary.json # Evaluation summaries
├── config/
│   └── acquire.yaml      # Auto-acquisition config
└── scripts/
    └── acquire_sources.py # Automated source acquisition
```

---

## 🎯 Usage

### Web Portal (Recommended)

```bash
# Launch the portal
streamlit run src/app/app.py

# Or use launcher script
./run_ui.sh
```

### Command-Line RAG (Phase 2 CLI)

```bash
# Direct query
python -m src.rag.generate "What hallucination rates did Dahl find?"

# Custom settings
python -m src.rag.generate "your query" \
  --model claude-sonnet-4.5 \
  --retrieval-mode hybrid \
  --use-rerank
```

### Evaluation

```bash
# Run 20-query test set
python -m src.eval.run_eval

# Baseline comparison (no reranking)
python -m src.eval.run_eval --no-rerank

# Generate summary tables
python -m src.eval.summarize
```

### Build Index (First-Time Setup)

```bash
# Parse → Chunk → Embed all 22 sources
python -m src.ingest.build_index
```

### Auto-Acquire New Sources

```bash
python scripts/acquire_sources.py --dry-run  # Preview
python scripts/acquire_sources.py            # Download
```

---

## 📊 Data Corpus

**22 Sources** (1,672 chunks total):

| Category | Count | Examples |
|----------|-------|----------|
| Peer-reviewed papers | 8 | Dahl2024, Magesh2024, LegalBench2024, ContractNLI2021 |
| Preprints | 4 | HalluLens2025, JudgeRank2025, HalluGraph2026, Han2026 |
| Court orders | 3 | MataOrder2023, Moore2025, GenOrder2023 |
| Model reports | 3 | GPT4Report2023, GeminiReport2024, Claude3Card2024 |
| Policy reports | 2 | AIIndex2025, Andreoni2025 |
| Legal NLP datasets | 2 | MAUD2023, Choi2023 |

**Key Sources**:
- **Dahl et al. (2024)**: Legal hallucinations study (58%-88% hallucination rates)
- **Magesh et al. (2024)**: LegalBench-RAG benchmark
- ***Mata v. Avianca* (S.D.N.Y. 2023)**: AI-generated fake citations sanctions case
- **OpenAI GPT-4 Technical Report**: Model capabilities and limitations

**Index**: FAISS vector store with sentence-transformers embeddings (`all-MiniLM-L6-v2`)

See [data/data_manifest.csv](data/data_manifest.csv) for complete metadata.

---

## 🔧 Configuration

### API Keys (.env file)

```bash
OPENAI_API_KEY=sk-...
ANTHROPIC_API_KEY=sk-ant-...
COURTLISTENER_API_KEY=...  # Optional for legal doc acquisition
```

### Acquisition Config (config/acquire.yaml)

```yaml
papers:
  queries:
    - "legal hallucination large language model"
  year_from: 2020
  max_per_query: 15
```

---

## 📈 Evaluation Metrics

### Phase 2 Results

- **Avg Groundedness**: 3.2/4 (answers grounded in retrieved evidence)
- **Avg Citation Precision**: 3.45/4 (citations accurately reference sources)
- **Overall Score**: 3.33/4
- **Test Set**: 20 queries (10 direct / 5 synthesis / 5 edge)

### Metrics Tracked

1. **Groundedness / Faithfulness (1-4)**:
   - 4: Correctly grounded; citations correct; uncertainty stated when evidence is weak
   - 3: Mostly correct; minor citation/format issues
   - 2: Partially correct; key omissions or weak grounding
   - 1: Not usable; hallucinated claims or fabricated citations

2. **Citation Precision (1-4)**:
   - Do cited sources match expected sources?
   - Are there spurious citations from irrelevant sources?
   - Are all chunk_ids valid (exist in retrieval context)?

### Query Set Composition

`src/eval/queries.jsonl` contains:
- **10 direct** (single-source factual): "What hallucination rates did Dahl et al. find?"
- **5 synthesis** (cross-source comparison): "Compare Dahl2024 and Magesh2024 findings"
- **5 edge/refusal** (out-of-corpus): "Does the corpus discuss EU AI Act?" (expected: refusal)

### Enhancement: Cross-Encoder Reranking

Baseline: Hybrid search (BM25 + Vector) → Top-20 chunks
Enhanced: Baseline + Cross-encoder reranking (`ms-marco-MiniLM-L-6-v2`) → Top-5 chunks

```bash
# With reranking (enhanced)
python -m src.eval.run_eval

# Without reranking (baseline)
python -m src.eval.run_eval --no-rerank

# Generate comparison
python -m src.eval.summarize
```

Outputs:
- `outputs/eval_results_table.csv` - Per-query scores
- `outputs/eval_comparison_table.csv` - Rerank vs. no-rerank comparison
- `outputs/failure_analysis.md` - Detailed failure case analysis

---

## 🛡️ Trust & Citation Resolution

### Citation Format

All citations use: **(source_id, chunk_id)**

Example: `"LLMs hallucinate legal citations at rates up to 69% (Dahl2024, Dahl2024_chunk_0012)."`

### Citation Metadata

Each citation includes:
- **chunk_id**: Unique chunk identifier (e.g., `Dahl2024_chunk_0012`)
- **source_id**: Source document identifier (e.g., `Dahl2024`)
- **page**: Page number in original PDF
- **section**: Section/heading location
- **text**: Full chunk text (for verification)

### How to Verify a Citation

1. **Find the chunk**: Search `data/processed/chunks.jsonl` for the `chunk_id`
2. **Find the source**: Look up `source_id` in `data/data_manifest.csv` to get:
   - Title, authors, year, venue
   - `url_or_doi`: DOI or URL
   - `raw_path`: Local PDF path
3. **Verify in PDF**: Open PDF at `raw_path`, go to page number, confirm text matches

Example:
```
Citation: (Dahl2024, Dahl2024_chunk_0012)
→ chunks.jsonl: {"chunk_id": "Dahl2024_chunk_0012", "locator": {"page": 8, "section": "Results"}, ...}
→ data_manifest.csv: Dahl2024 → "Large Legal Fictions..." → data/raw/large_legal_fictions.pdf
→ Open PDF page 8, Results section → verify text
```

### Trust Behaviors

1. **Mandatory Citations**: Every answer includes inline citations for each major claim
2. **Explicit Refusal**: If evidence is insufficient:
   ```
   "No evidence found in the corpus for this claim.
   Suggested next step: [specific recommendation]."
   ```
3. **Conflict Detection**: When evidence contradicts, system states disagreement and cites both sides
4. **Weak Evidence Hedging**: Partial evidence flagged with "limited evidence suggests" + citation
5. **Automatic Verification**: `trust.py` checks that every cited chunk_id exists in context
6. **Full Logging**: All queries, chunks, outputs, and verification results saved to `logs/`

### Trust Report Format

```json
{
  "total_citations": 5,
  "valid_citations": 5,
  "invalid_citations": 0,
  "citation_accuracy": 1.0,
  "warnings": [],
  "grounding_status": "pass"
}
```

---

## 🏗️ Architecture

### Phase 2 → Phase 3 Upgrade

```
Phase 2 (CLI)          Phase 3 (Web Portal)
-------------          --------------------
RAG pipeline     →     Reused via imports
Evaluation       →     Dashboard page
Logs (files)     →     Threads + UI history
None             →     Evidence table generation
None             →     Markdown/CSV export
None             →     Cached retriever (2-3x faster)
```

**Design Principle**: Maximum code reuse. UI calls Phase 2 functions directly.

### RAG Pipeline Flow

```
User Query
    ↓
Hybrid Retrieval (Vector + BM25)
    ↓
Cross-Encoder Reranking (optional)
    ↓
Top-K Context Chunks
    ↓
LLM Generation (GPT-4o/Claude)
    ↓
Citation Verification
    ↓
Trust Report + Answer
    ↓
Thread Auto-Save
```

### Thread Schema

```json
{
  "thread_id": "uuid",
  "timestamp": "ISO-8601",
  "query": "user question",
  "model": "gpt-4o",
  "retrieval_mode": "hybrid",
  "use_rerank": true,
  "answer": "generated response with citations",
  "context_chunks": [
    {
      "chunk_id": "Dahl2024_chunk_0006",
      "source_id": "Dahl2024",
      "text": "...",
      "locator": {"page": 12, "section": "Results"}
    }
  ],
  "grounding_report": {
    "total_citations": 5,
    "valid_citations": 5,
    "citation_accuracy": 1.0,
    "warnings": []
  }
}
```

### Log Schema

Every run is saved to `logs/runs.jsonl` (single queries) and `logs/eval_runs.jsonl` (evaluation batches):

```json
{
  "query": "the user query",
  "answer": "generated answer text",
  "model": "gpt-4o",
  "retrieval_mode": "hybrid",
  "use_rerank": true,
  "prompt_version": "phase2_rag_v1",
  "context_chunks": [
    {
      "chunk_id": "Dahl2024_chunk_0012",
      "source_id": "Dahl2024",
      "locator": {"page": 8, "section": "Results", "para": 2}
    }
  ],
  "grounding_report": {
    "valid_citations": [["Dahl2024", "Dahl2024_chunk_0012"]],
    "invalid_citations": [],
    "citation_count": 3,
    "all_valid": true,
    "has_refusal": false,
    "warnings": []
  },
  "timestamp": "2026-02-15T12:00:00+00:00"
}
```

---

## 🧪 Testing

### Smoke Test (< 5 minutes)

```bash
# 1. Build index
python -m src.ingest.build_index

# 2. Run single query
python -m src.rag.generate "What sanctions were imposed in Mata v. Avianca?"

# Expected output:
#   - Answer with inline citations like (MataOrder2023, MataOrder2023_chunk_0003)
#   - Retrieved Evidence section with chunk IDs and locators
#   - Trust Check footer with citation verification

# 3. Verify log entry
tail -1 logs/runs.jsonl | python -m json.tool
```

### Full Test Workflow (Web Portal)

```bash
# Launch portal
streamlit run src/app/app.py

# Test sequence:
# 1. Ask page: Submit query, verify citations
# 2. Threads page: View history, export Markdown
# 3. Artifacts page: Generate evidence table, download CSV
# 4. Evaluation page: View metrics and failure cases
```

---

## 🎓 For Graders/TAs

### Quick Run (< 5 minutes)

1. `pip install -r requirements.txt`
2. Set API keys in `.env`
3. `streamlit run src/app/app.py`

**No path configuration needed!** Code auto-configures imports.

### What to Test

1. **Ask page**: Submit "What hallucination rates did Dahl find?" → verify citations
2. **Threads page**: Browse history → export to Markdown
3. **Artifacts page**: Select thread → generate evidence table → download CSV
4. **Evaluation page**: View metrics (Groundedness, Citation Precision, Overall)

### Sample Artifacts Included

Pre-generated examples in `outputs/`:
- Evidence tables: `outputs/artifacts/evidence_table_*.csv`
- Evaluation summaries: `outputs/eval_*_summary.json`
- Thread exports: `logs/threads/*.json`

See [QUICKSTART_FOR_GRADERS.md](QUICKSTART_FOR_GRADERS.md) for detailed testing workflow.

---

## 📖 Documentation

- **[QUICKSTART_FOR_GRADERS.md](QUICKSTART_FOR_GRADERS.md)** - 5-minute setup guide for TAs
- **[PHASE3_FINAL_REPORT.md](PHASE3_FINAL_REPORT.md)** - Comprehensive 10-page technical report
- **[UI_ENHANCEMENT_COMPLETE.md](UI_ENHANCEMENT_COMPLETE.md)** - UI enhancement details
- **[INSTALL_GUIDE.md](INSTALL_GUIDE.md)** - Detailed installation instructions
- **[scripts/README_ACQUIRE.md](scripts/README_ACQUIRE.md)** - Auto-acquisition guide

---

## 🚀 Performance

### Caching Optimizations

- **FAISS Index**: Cached across sessions (prevents reloading)
- **Thread Lists**: 1-hour cache TTL (100ms → 10ms load time)
- **Individual Threads**: 10-minute cache TTL
- **Evaluation Data**: 1-hour cache TTL
- **Retriever Warmup**: Pre-loads on first page visit

### Performance Comparison

| Operation | Before | After | Speedup |
|-----------|--------|-------|---------|
| First Query | 5-7s | 3-5s | 1.5x |
| Thread List Load | 100-200ms | 10-20ms | 10x |
| Subsequent Queries | 3-5s | 1-2s | 2.5x |
| Thread Detail Load | 50-100ms | 5-10ms | 10x |

**Result**: **2-3x faster** user experience

---

## 📋 Dependencies

All dependencies in [requirements.txt](requirements.txt):

**Phase 2 (RAG Pipeline)**:
- openai
- anthropic
- sentence-transformers
- faiss-cpu
- rank-bm25

**Phase 3 (Web Portal)**:
- streamlit>=1.31.0
- tabulate
- python-slugify

**Utils**:
- pandas
- pdfplumber
- tqdm
- jsonlines

```bash
pip install -r requirements.txt
```

---

## 🛠️ Troubleshooting

### ModuleNotFoundError: No module named 'src'

**Should not happen!** Code auto-configures paths via `src/config.py`.

If it does:
```bash
export PYTHONPATH=$(pwd):$PYTHONPATH
streamlit run src/app/app.py
```

### API Key Issues

```bash
ls -la .env      # Should exist
cat .env         # Should contain OPENAI_API_KEY and ANTHROPIC_API_KEY
```

### Streamlit Port Already in Use

```bash
streamlit run src/app/app.py --server.port 8502
```

### Other Issues

See [INSTALL_GUIDE.md](INSTALL_GUIDE.md) for comprehensive troubleshooting.

---

## 🔬 Advanced Usage

### Custom Queries

Edit `src/eval/queries.jsonl` and run:
```bash
python -m src.eval.run_eval
```

### Add New Sources

```bash
# Auto-acquire from arXiv/SSRN
python scripts/acquire_sources.py

# Rebuild index
python -m src.ingest.build_index
```

### Export Thread Programmatically

```python
from src.threads.manager import load_thread
from src.app.utils.export import export_thread_markdown

thread = load_thread("thread_id")
export_thread_markdown(thread, "output.md")
```

### Generate Evidence Table via API

```python
from src.artifacts.evidence_table import generate_evidence_table
from src.threads.manager import load_thread
from src.rag.retrieve import get_retriever

thread = load_thread("thread_id")
retriever = get_retriever()
chunks = retriever.search(thread.query, top_k=10)

result = generate_evidence_table(
    thread_id=thread.thread_id,
    query=thread.query,
    answer=thread.answer,
    context_chunks=chunks,
    model="gpt-4o"
)
print(f"Evidence table saved to {result['csv_path']}")
```

---

## 📝 License & Attribution

Educational project for LegalTech + GenAI Research.

**AI Usage**: Claude Code used for:
- Prompt engineering
- Code scaffolding
- Documentation generation

See `AI_USAGE.md` for detailed attribution.

---

## 🎯 Summary

**Quick Start**:
```bash
streamlit run src/app/app.py
```

**Key Features**:
- Citation-grounded answers with (source_id, chunk_id) format
- Trust verification with explicit refusal for out-of-corpus queries
- Thread history with Markdown/CSV export
- Evidence table generation with claim-evidence extraction
- Evaluation dashboard with metrics and failure analysis
- Enhanced UI with animations and 2-3x performance boost

**Time to first query**: < 5 minutes
**No configuration needed**: Works on any machine with Python 3.9+

---

## 📊 Sample Artifacts

Pre-generated examples in `outputs/` folder:
- **Evidence Tables**: `outputs/artifacts/evidence_table_*.csv` (claim-evidence pairs with confidence)
- **Evaluation Summaries**: `outputs/eval_*_summary.json` (metrics and failure analysis)
- **Thread History**: `logs/threads/*.json` (full query context with citations)

All artifacts include full citation traceability with chunk_id and source_id references.

---

**Built with Phase 2 foundation + Phase 3 enhancements = Production-ready research portal** ✨
