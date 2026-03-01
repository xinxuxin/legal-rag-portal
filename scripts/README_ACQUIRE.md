# Auto-Acquisition Script Guide

## Overview

`acquire_sources.py` automatically finds, downloads, and catalogs legal research sources:
- **Papers**: Via OpenAlex (free, open access, peer-reviewed proxy)
- **Legal Documents**: Via CourtListener (US case law)

**Key Features**:
- ✅ Automatic deduplication (DOI, URL, SHA256)
- ✅ Preserves existing files (never deletes)
- ✅ Updates manifest incrementally
- ✅ Comprehensive logging (JSONL format)
- ✅ Dry-run mode for previewing

---

## Installation

```bash
# Install required dependencies
pip install requests pyyaml python-slugify

# Optional: Set CourtListener API key for higher rate limits
export COURTLISTENER_API_KEY="your_key_here"
```

---

## Quick Start

### 1. Preview Mode (Dry Run)

```bash
# See what would be downloaded without actually downloading
python scripts/acquire_sources.py --dry-run
```

### 2. Real Run

```bash
# Download and update manifest
python scripts/acquire_sources.py --config config/acquire.yaml
```

### 3. Rebuild Index

```bash
# After acquiring new sources, rebuild the index
python -m src.ingest.build_index
```

---

## Configuration (`config/acquire.yaml`)

### Paper Settings

```yaml
papers:
  provider: openalex
  queries:
    - "legal hallucination large language model"
    - "retrieval augmented generation legal domain"
  year_from: 2020              # Minimum publication year
  max_per_query: 15            # Max results per query
  require_open_access: true    # Only download OA papers (recommended)
  require_peer_review_proxy: true  # Filter for journal-article type
  tags:
    - legal_hallucination
    - LLM
```

**Customization**:
- Add more queries to `queries` list
- Adjust `year_from` to change time window
- Set `require_open_access: false` to attempt downloading paywalled papers (may fail)

### Legal Document Settings

```yaml
law:
  provider: courtlistener
  queries:
    - "generative AI sanctions"
    - "ChatGPT hallucinated citation"
  max_per_query: 10
  tags:
    - AI_sanctions
    - court_order
```

**Customization**:
- Add legal search terms to `queries`
- Adjust `max_per_query` for more/fewer results
- Change `tags` to categorize results

---

## How Deduplication Works

The script prevents downloading duplicates using **three layers**:

### 1. DOI Deduplication (Papers)
- Normalizes DOIs: `https://doi.org/10.1234/abc` → `10.1234/abc`
- Checks against existing manifest entries
- Skips if DOI already exists

### 2. URL Deduplication (All Sources)
- Compares canonical URLs
- Works for both papers and legal documents
- Skips if URL already in manifest

### 3. SHA256 Deduplication (File Content)
- Computes hash of existing files in `data/raw/`
- After download, checks if file content already exists
- **Deletes duplicate file** if hash matches (preserves original)
- Prevents same document with different filename/URL

### Preservation Guarantee

**Existing files are NEVER deleted** by the script:
- If DOI/URL exists → skip download
- If file hash exists → delete new download, keep original
- Manifest upsert only fills missing fields (never overwrites)

---

## Logging

Every run creates a log file: `logs/acquire_YYYYMMDD_HHMMSS.jsonl`

### Log Entry Types

**CONFIG_SNAPSHOT** (first line):
```json
{"action": "CONFIG_SNAPSHOT", "config": {...}, "timestamp": "2026-02-18 12:00:00"}
```

**DOWNLOADED** (successful):
```json
{
  "action": "DOWNLOADED",
  "kind": "paper",
  "title": "...",
  "source_id": "Dahl2024",
  "raw_path": "data/raw/...",
  "url_or_doi": "https://doi.org/...",
  "sha256": "abc123..."
}
```

**SKIPPED_DUP** (duplicate found):
```json
{
  "action": "SKIPPED_DUP",
  "kind": "paper",
  "reason": "doi_exists",  // or "url_exists" or "sha256_exists"
  "title": "...",
  "doi": "10.1234/abc"
}
```

**FAILED** (download error):
```json
{
  "action": "FAILED",
  "kind": "law",
  "title": "...",
  "url": "...",
  "error": "404 Not Found"
}
```

**MANIFEST_UPSERT** (added to manifest):
```json
{
  "action": "MANIFEST_UPSERT",
  "source_id": "Dahl2024",
  "url_or_doi": "https://doi.org/..."
}
```

**SUMMARY** (last line):
```json
{
  "action": "SUMMARY",
  "new_entries": 5,
  "total_entries": 27,
  "dry_run": false
}
```

### Analyzing Logs

```bash
# Count downloads
grep '"action": "DOWNLOADED"' logs/acquire_*.jsonl | wc -l

# List failed downloads
grep '"action": "FAILED"' logs/acquire_*.jsonl

# Count duplicates skipped
grep '"action": "SKIPPED_DUP"' logs/acquire_*.jsonl | wc -l

# View summary
tail -1 logs/acquire_*.jsonl
```

---

## Source ID Generation

The script generates `source_id` values following your existing convention:

**Pattern**: `FirstAuthorLastName + Year`

Examples:
- "Dahl, Magesh, Suzgun, Ho" + 2024 → `Dahl2024`
- "Judge P. Kevin Castel" + 2023 → `Castel2023`

**Collision Handling**:
- If `Dahl2024` exists, tries `Dahl2024_2`
- If still collides, tries `Dahl2024_3`, etc.
- Last resort: `Dahl2024_1708281234` (with timestamp)

---

## Advanced Usage

### Custom Config File

```bash
python scripts/acquire_sources.py --config my_custom_config.yaml
```

### Search Only Papers

Edit `config/acquire.yaml`:
```yaml
papers:
  # ... keep settings

law:
  queries: []  # Empty = skip
```

### Search Only Legal Documents

```yaml
papers:
  queries: []  # Empty = skip

law:
  # ... keep settings
```

### Increase Results Per Query

```yaml
papers:
  max_per_query: 50  # Default is 15

law:
  max_per_query: 30  # Default is 10
```

### Add More Queries

```yaml
papers:
  queries:
    - "legal hallucination large language model"
    - "retrieval augmented generation legal domain"
    - "AI legal research reliability"
    - "ChatGPT attorney citations"
    - "LLM factual accuracy legal domain"  # Add new queries
    - "generative AI legal ethics"
```

---

## API Rate Limits

### OpenAlex
- **No authentication required**
- Rate limit: ~100,000 requests/day
- Polite usage: Add email to User-Agent (recommended but optional)

### CourtListener
- **Without API key**: 5,000 requests/day, 50/hour
- **With API key**: Higher limits

To get a free API key:
1. Sign up at https://www.courtlistener.com/register/
2. Generate key at https://www.courtlistener.com/api/rest-info/
3. Set environment variable:
   ```bash
   export COURTLISTENER_API_KEY="your_key_here"
   ```

---

## Troubleshooting

### Issue: "No candidates found"
**Cause**: Query too specific or restrictive filters
**Solution**:
- Try broader queries
- Set `require_open_access: false` (may get paywall errors)
- Lower `year_from` value

### Issue: "Download failed: 403 Forbidden"
**Cause**: Publisher blocks automated access
**Solution**:
- This is expected for some papers (paywalls)
- Check log for `FAILED` entries
- Manually download if needed

### Issue: "All results skipped as duplicates"
**Cause**: Already downloaded in previous run
**Solution**:
- This is correct behavior!
- Try different/broader queries
- Check `logs/acquire_*.jsonl` for `SKIPPED_DUP` entries

### Issue: "ModuleNotFoundError: No module named 'slugify'"
**Solution**:
```bash
pip install python-slugify
```

### Issue: "SHA256 hash takes too long"
**Cause**: Large files in `data/raw/`
**Solution**:
- Normal for PDFs (10-50MB each)
- Wait for completion (shows progress bar)

---

## Best Practices

### 1. Start with Dry Run
```bash
python scripts/acquire_sources.py --dry-run
```
Review what would be downloaded before committing.

### 2. Incremental Queries
Don't run all queries at once. Start small:
```yaml
papers:
  queries:
    - "legal hallucination large language model"  # Just one query
  max_per_query: 5  # Just 5 results
```

### 3. Review Logs After Each Run
```bash
# Check what was downloaded
grep DOWNLOADED logs/acquire_*.jsonl

# Check failures
grep FAILED logs/acquire_*.jsonl
```

### 4. Rebuild Index After Acquisition
```bash
python -m src.ingest.build_index
```
This parses new PDFs and updates the search index.

### 5. Version Control
Commit config changes and logs:
```bash
git add config/acquire.yaml logs/acquire_*.jsonl data/data_manifest.csv
git commit -m "Auto-acquired 5 new papers on legal hallucination"
```

---

## Example Workflow

### Scenario: Add papers on "AI legal ethics"

1. **Update config**:
   ```yaml
   papers:
     queries:
       - "artificial intelligence legal ethics"
       - "generative AI attorney responsibility"
     max_per_query: 10
   ```

2. **Dry run**:
   ```bash
   python scripts/acquire_sources.py --dry-run
   ```
   Review output: "Would download: ..."

3. **Real run**:
   ```bash
   python scripts/acquire_sources.py
   ```

4. **Check log**:
   ```bash
   tail -20 logs/acquire_*.jsonl
   ```
   Verify downloads and no unexpected failures

5. **Rebuild index**:
   ```bash
   python -m src.ingest.build_index
   ```

6. **Test in Phase 3 UI**:
   ```bash
   streamlit run src/app/app.py
   ```
   Query: "What are the ethical risks of AI for attorneys?"
   Verify new papers appear in results

---

## Integration with Phase 2/3

### Manifest Compatibility

The script generates manifest entries matching your existing format:

| Field | Example | Notes |
|-------|---------|-------|
| `source_id` | `Dahl2024` | Auto-generated, unique |
| `title` | `"Large Legal Fictions..."` | From API |
| `authors` | `"Dahl, Magesh, Suzgun, Ho"` | First 5 authors |
| `year` | `2024` | Publication year |
| `source_type` | `paper` or `court_order` | Based on source |
| `venue` | `"Journal of Legal Analysis"` | Journal/court name |
| `url_or_doi` | `https://doi.org/...` | Canonical identifier |
| `raw_path` | `data/raw/...pdf` | Downloaded file |
| `processed_path` | (empty) | Filled by `build_index` |
| `tags` | `legal_hallucination,LLM` | From config |
| `relevance_note` | `"OpenAlex work; gold access"` | Auto-generated |

### Phase 2 Pipeline

After acquisition:
```bash
# 1. Parse new PDFs
python -m src.ingest.build_index

# 2. Run evaluation with expanded corpus
python -m src.eval.run_eval

# 3. Check improved coverage
python -m src.eval.summarize
```

### Phase 3 UI

New sources automatically appear:
- **Ask page**: New sources in retrieval results
- **Threads page**: Citations to new sources
- **Artifacts page**: Evidence from new sources
- **Evaluation page**: Metrics on expanded corpus

---

## Reproducibility

For your Phase 3 submission, document acquisition in final report:

### Report Section: "Corpus Acquisition"

```markdown
## Corpus Acquisition

Sources were acquired using an automated script (`scripts/acquire_sources.py`)
with reproducible configuration (`config/acquire.yaml`).

**Acquisition Date**: 2026-02-18
**Total Sources**: 27 (22 existing + 5 newly acquired)

**Search Queries (Papers)**:
- "legal hallucination large language model" (15 results, 5 downloaded, 10 duplicates)
- "retrieval augmented generation legal domain" (12 results, 3 downloaded, 9 duplicates)

**Search Queries (Legal Documents)**:
- "generative AI sanctions" (8 results, 2 downloaded, 6 duplicates)

**Deduplication**: DOI, URL, and SHA256 hash-based
**Peer Review Proxy**: Filtered for `type=journal-article` in OpenAlex
**Open Access**: Required for all papers (avoid paywall issues)

**Acquisition Log**: `logs/acquire_20260218_120000.jsonl`
```

---

## File Locations

```
phrase2/
├── scripts/
│   ├── acquire_sources.py          # Main script
│   └── README_ACQUIRE.md           # This file
├── config/
│   └── acquire.yaml                # Configuration
├── data/
│   ├── raw/                        # Downloaded files (preserved)
│   └── data_manifest.csv           # Updated incrementally
└── logs/
    └── acquire_YYYYMMDD_HHMMSS.jsonl  # Run logs
```

---

## Support

### Questions?
1. Check logs: `tail -50 logs/acquire_*.jsonl`
2. Dry run: `python scripts/acquire_sources.py --dry-run`
3. Review this README

### Common Questions

**Q**: Can I run multiple times safely?
**A**: Yes! Deduplication ensures no duplicates.

**Q**: Will it delete existing files?
**A**: Never. Existing files are preserved.

**Q**: How do I add my own PDFs manually?
**A**:
1. Copy PDF to `data/raw/`
2. Add row to `data_manifest.csv`
3. Run `python -m src.ingest.build_index`

**Q**: Can I use different APIs?
**A**: Yes! Modify `search_openalex()` or `search_courtlistener()` functions.

---

**Happy Acquiring! 🚀**
