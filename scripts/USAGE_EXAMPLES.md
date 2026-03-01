# Usage Examples for Auto-Acquisition Script

## Quick Test (Recommended First Step)

```bash
# Test with relaxed filters (broader queries)
python scripts/acquire_sources.py --config config/acquire_test.yaml --dry-run
```

This will show you what would be downloaded without actually downloading anything.

---

## Example 1: Add Papers on Legal AI

**Goal**: Find recent peer-reviewed papers on legal AI hallucination

### Step 1: Update `config/acquire.yaml`

```yaml
papers:
  queries:
    - "legal artificial intelligence hallucination"
  year_from: 2023
  max_per_query: 10
  require_open_access: true
  require_peer_review_proxy: true
```

### Step 2: Dry Run

```bash
python scripts/acquire_sources.py --dry-run
```

Expected output:
```
Found 8 candidates
[DRY RUN] Would download: Hallucinations in Legal AI Systems
[DRY RUN] Would download: Evaluating Factual Accuracy in LegalTech
...
```

### Step 3: Real Run

```bash
python scripts/acquire_sources.py
```

Expected output:
```
Downloaded: data/raw/hallucinations_in_legal_ai_2024.pdf
Downloaded: data/raw/evaluating_factual_accuracy_2023.pdf
✓ Manifest saved: data/data_manifest.csv
  Total entries: 27 (was 22)
```

### Step 4: Rebuild Index

```bash
python -m src.ingest.build_index
```

---

## Example 2: Add Court Cases (Requires API Key)

**Goal**: Find recent court cases involving AI

### Step 1: Get CourtListener API Key

1. Sign up: https://www.courtlistener.com/register/
2. Get key: https://www.courtlistener.com/api/rest-info/
3. Set environment variable:
   ```bash
   export COURTLISTENER_API_KEY="your_key_here"
   ```

### Step 2: Update `config/acquire.yaml`

```yaml
law:
  queries:
    - "artificial intelligence"
    - "generative AI"
  max_per_query: 5
```

### Step 3: Run

```bash
python scripts/acquire_sources.py
```

---

## Example 3: Manual Addition

**Scenario**: You have a PDF you want to add manually

### Step 1: Copy PDF to `data/raw/`

```bash
cp ~/Downloads/important_paper.pdf data/raw/
```

### Step 2: Add Entry to `data_manifest.csv`

Add a new row:
```csv
Important2024,"Important Paper Title","Smith, Jones",2024,paper,"Important Journal","https://example.com",data/raw/important_paper.pdf,,"legal_AI,important","Critical paper on legal AI"
```

### Step 3: Rebuild Index

```bash
python -m src.ingest.build_index
```

---

## Example 4: Troubleshooting - No Results Found

If you get "Found 0 candidates":

### Option A: Broaden Query

```yaml
papers:
  queries:
    - "large language model"  # Instead of specific "legal hallucination LLM"
  year_from: 2020              # Instead of 2024
  require_peer_review_proxy: false  # Allow all types
```

### Option B: Try Different Query

```bash
# Test query on OpenAlex website first:
# https://openalex.org/works?search=your+query+here

# If you find results there, use that query in config
```

### Option C: Check API Status

```bash
# Test OpenAlex directly
curl "https://api.openalex.org/works?search=legal+AI"
```

---

## Example 5: Incremental Acquisition

**Scenario**: Add sources gradually over time

### Week 1: Legal Hallucination Papers

```yaml
papers:
  queries:
    - "legal hallucination"
  max_per_query: 5
```

```bash
python scripts/acquire_sources.py
# Added 5 papers
```

### Week 2: RAG Systems Papers

```yaml
papers:
  queries:
    - "retrieval augmented generation"
  max_per_query: 5
```

```bash
python scripts/acquire_sources.py
# Added 4 papers (1 was duplicate from week 1)
```

### Week 3: Ethics Papers

```yaml
papers:
  queries:
    - "AI legal ethics"
  max_per_query: 5
```

```bash
python scripts/acquire_sources.py
# Added 5 papers
```

**Total**: 14 new papers over 3 weeks, no duplicates!

---

## Example 6: Checking What Was Downloaded

### View Recent Log

```bash
# Show last 20 lines of most recent log
tail -20 logs/acquire_*.jsonl
```

### Count Downloads

```bash
# Count successful downloads
grep '"action": "DOWNLOADED"' logs/acquire_20260218_*.jsonl | wc -l
```

### List Downloaded Files

```bash
# Extract filenames from log
grep '"action": "DOWNLOADED"' logs/acquire_*.jsonl | \
  grep -o '"raw_path": "[^"]*"' | \
  cut -d'"' -f4
```

### Check Duplicates Skipped

```bash
# See what was skipped and why
grep '"action": "SKIPPED_DUP"' logs/acquire_*.jsonl | \
  python3 -m json.tool
```

---

## Example 7: Custom Source Types

**Scenario**: You want to add dataset papers

### Modify Script (Optional)

In `scripts/acquire_sources.py`, you can customize source_type:

```python
# Around line 360, change:
source_type="paper",

# To:
source_type="dataset" if "dataset" in title.lower() else "paper",
```

Or just use tags:

```yaml
papers:
  queries:
    - "legal NLP dataset"
  tags:
    - dataset
    - NLP
```

---

## Example 8: Very Specific Search

**Goal**: Find papers by a specific author on a specific topic

### OpenAlex Author Search

```yaml
papers:
  queries:
    - "Dahl legal hallucination"  # Author name + topic
  year_from: 2020
  max_per_query: 20
  require_open_access: true
```

### Alternative: Use OpenAlex Author ID

Modify script to use author filter:

```python
# In search_openalex(), add to filters:
filters.append("author.id:A5012345678")  # OpenAlex author ID
```

---

## Example 9: Verify Deduplication

**Test**: Download same query twice

### Run 1:

```bash
python scripts/acquire_sources.py
# Downloaded: 5 papers
```

### Run 2: (Same config)

```bash
python scripts/acquire_sources.py
# Output:
# Found 5 candidates
# [All skipped as duplicates]
# New entries: 0
```

Check log:
```bash
grep SKIPPED_DUP logs/acquire_*.jsonl
# {"action": "SKIPPED_DUP", "reason": "doi_exists", ...}
```

**✓ Deduplication works!**

---

## Example 10: Recovery from Failed Downloads

**Scenario**: Some downloads failed due to network issues

### Check Failed Downloads

```bash
grep '"action": "FAILED"' logs/acquire_*.jsonl
```

Output:
```json
{"action": "FAILED", "title": "Paper X", "url": "...", "error": "Timeout"}
{"action": "FAILED", "title": "Paper Y", "url": "...", "error": "404"}
```

### Re-run Script

```bash
# Simply re-run - successful downloads are deduplicated
python scripts/acquire_sources.py
```

**Note**:
- Successfully downloaded papers: skipped (deduplicated)
- Failed papers: retry download
- 404 errors: will fail again (remove from query or ignore)

---

## Real-World Workflow

### Day 1: Initial Setup

```bash
# 1. Test with dry run
python scripts/acquire_sources.py --dry-run

# 2. Run for real
python scripts/acquire_sources.py

# 3. Rebuild index
python -m src.ingest.build_index

# 4. Check in UI
streamlit run src/app/app.py
```

### Day 2: Add More Sources

```bash
# 1. Edit config (add new queries)
nano config/acquire.yaml

# 2. Dry run
python scripts/acquire_sources.py --dry-run

# 3. Run
python scripts/acquire_sources.py

# 4. Rebuild index
python -m src.ingest.build_index
```

### Day 3: Analysis

```bash
# Count total sources
wc -l data/data_manifest.csv

# View recent additions
tail -5 data/data_manifest.csv

# Check logs
cat logs/acquire_*.jsonl | grep DOWNLOADED
```

---

## Tips

1. **Start Small**: Use `max_per_query: 5` initially
2. **Dry Run First**: Always test with `--dry-run`
3. **Check Logs**: Review `logs/acquire_*.jsonl` after each run
4. **Rebuild Index**: Don't forget `python -m src.ingest.build_index`
5. **Version Control**: Commit manifest and logs

---

## Common Commands Reference

```bash
# Dry run
python scripts/acquire_sources.py --dry-run

# Real run
python scripts/acquire_sources.py

# Custom config
python scripts/acquire_sources.py --config my_config.yaml

# Rebuild index
python -m src.ingest.build_index

# Check manifest
wc -l data/data_manifest.csv

# View logs
tail -50 logs/acquire_*.jsonl

# Count downloads
grep DOWNLOADED logs/acquire_*.jsonl | wc -l

# Count duplicates
grep SKIPPED_DUP logs/acquire_*.jsonl | wc -l

# List failures
grep FAILED logs/acquire_*.jsonl
```
