#!/usr/bin/env python3
"""
Auto-acquisition script for legal research sources.

Automatically finds, downloads, and catalogs:
- Peer-reviewed papers (via OpenAlex)
- Legal documents (via CourtListener)

Features:
- Automatic deduplication (DOI, URL, SHA256)
- Manifest upsert (preserves existing entries)
- Comprehensive logging (JSONL format)
- Configurable via YAML

Usage:
    python scripts/acquire_sources.py --config config/acquire.yaml
    python scripts/acquire_sources.py --dry-run  # Preview only
"""
from __future__ import annotations

import os
import re
import json
import hashlib
import time
import argparse
from dataclasses import dataclass
from typing import Optional, List, Dict, Any, Tuple, Set
from pathlib import Path

import requests
import pandas as pd
import yaml
from tqdm import tqdm
from slugify import slugify


# API endpoints
OPENALEX_URL = "https://api.openalex.org/works"
COURTLISTENER_SEARCH_URL = "https://www.courtlistener.com/api/rest/v3/search/"


@dataclass
class Candidate:
    """Represents a potential source to acquire."""
    kind: str  # "paper" or "law"
    title: str
    year: Optional[int]
    authors: str
    venue: str
    source_type: str
    url_or_doi: str
    pdf_url: Optional[str]
    landing_url: Optional[str]
    provider_id: Optional[str]  # openalex_id / courtlistener_id
    tags: List[str]
    relevance_note: str = ""


class DedupeIndex:
    """Maintains deduplication indices for existing sources."""

    def __init__(self):
        self.dois: Set[str] = set()
        self.urls: Set[str] = set()
        self.sha256s: Set[str] = set()
        self.source_ids: Set[str] = set()

    def add_doi(self, doi: str):
        self.dois.add(normalize_doi(doi))

    def add_url(self, url: str):
        self.urls.add(url.strip())

    def add_sha256(self, hash_val: str):
        self.sha256s.add(hash_val)

    def add_source_id(self, sid: str):
        self.source_ids.add(sid)

    def has_doi(self, doi: str) -> bool:
        return normalize_doi(doi) in self.dois

    def has_url(self, url: str) -> bool:
        return url.strip() in self.urls

    def has_sha256(self, hash_val: str) -> bool:
        return hash_val in self.sha256s

    def has_source_id(self, sid: str) -> bool:
        return sid in self.source_ids


def normalize_doi(doi: str) -> str:
    """Normalize DOI to canonical form."""
    doi = (doi or "").strip().lower()
    doi = re.sub(r"^https?://(dx\.)?doi\.org/", "", doi)
    return doi


def sha256_file(path: str) -> str:
    """Compute SHA256 hash of a file."""
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def safe_write_bytes(path: str, content: bytes):
    """Write bytes to file, creating directories as needed."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(content)


def download_file(url: str, output_path: str, timeout: int = 60) -> str:
    """
    Download file from URL.

    Args:
        url: URL to download from
        output_path: Path to save file
        timeout: Request timeout in seconds

    Returns:
        Path to downloaded file

    Raises:
        requests.RequestException: If download fails
    """
    headers = {"User-Agent": "PRP-Acquirer/1.0 (Educational Research Project)"}
    r = requests.get(url, timeout=timeout, headers=headers, allow_redirects=True)
    r.raise_for_status()

    # Determine extension from content-type or URL
    content_type = r.headers.get("content-type", "").lower()
    if "pdf" in content_type:
        ext = ".pdf"
    elif "html" in content_type:
        ext = ".html"
    else:
        # Guess from URL
        ext = ".pdf" if url.endswith(".pdf") else ".html"

    # Append extension if not already present
    if not output_path.endswith(ext):
        output_path = output_path.rsplit(".", 1)[0] + ext

    safe_write_bytes(output_path, r.content)
    return output_path


def load_manifest(path: str) -> pd.DataFrame:
    """Load existing manifest or create empty one."""
    if not os.path.exists(path):
        cols = [
            "source_id", "title", "authors", "year", "source_type",
            "venue", "url_or_doi", "raw_path", "processed_path",
            "tags", "relevance_note"
        ]
        return pd.DataFrame(columns=cols)
    return pd.read_csv(path)


def build_dedupe_index(df: pd.DataFrame, out_dir: str) -> DedupeIndex:
    """Build deduplication index from existing manifest."""
    index = DedupeIndex()

    if len(df) == 0:
        return index

    for _, row in df.iterrows():
        # Add source_id
        source_id = str(row.get("source_id", "") or "")
        if source_id:
            index.add_source_id(source_id)

        # Add URL/DOI
        url_or_doi = str(row.get("url_or_doi", "") or "").strip()
        if url_or_doi:
            if "10." in url_or_doi:  # Likely a DOI
                index.add_doi(url_or_doi)
            index.add_url(url_or_doi)

        # Add SHA256 of existing files
        raw_path = str(row.get("raw_path", "") or "").strip()
        if raw_path:
            # Convert to absolute path if relative
            if not os.path.isabs(raw_path):
                raw_path = os.path.join(os.path.dirname(out_dir), raw_path)

            if os.path.exists(raw_path):
                try:
                    hash_val = sha256_file(raw_path)
                    index.add_sha256(hash_val)
                except Exception as e:
                    print(f"Warning: Could not hash {raw_path}: {e}")

    return index


def generate_source_id(
    title: str,
    authors: str,
    year: Optional[int],
    existing_ids: Set[str]
) -> str:
    """
    Generate unique source_id following existing convention.

    Pattern: FirstAuthorLastName + Year (e.g., "Dahl2024")
    If collision, append suffix (e.g., "Dahl2024_2")
    """
    # Extract first author last name
    if authors:
        # Try to get first author's last name
        first_author = authors.split(",")[0].strip()
        # Get last word (usually last name)
        last_name = first_author.split()[-1] if first_author else ""
        # Clean and capitalize
        last_name = re.sub(r"[^a-zA-Z]", "", last_name).capitalize()
    else:
        # Fallback to title slug
        last_name = slugify(title.split()[0])[:8].capitalize()

    year_str = str(year) if year else "XXXX"
    base_id = f"{last_name}{year_str}"

    # Ensure uniqueness
    if base_id not in existing_ids:
        return base_id

    # Try with suffix
    for i in range(2, 100):
        candidate = f"{base_id}_{i}"
        if candidate not in existing_ids:
            return candidate

    # Last resort: add timestamp
    return f"{base_id}_{int(time.time())}"


def upsert_manifest(df: pd.DataFrame, row: Dict[str, Any]) -> pd.DataFrame:
    """
    Upsert row into manifest.

    Updates existing row if url_or_doi matches, otherwise appends.
    """
    key = row["url_or_doi"]

    # Find existing row by url_or_doi
    mask = df["url_or_doi"].astype(str) == str(key)
    existing_indices = df.index[mask].tolist()

    if existing_indices:
        # Update existing row (only fill missing fields)
        idx = existing_indices[0]
        for col, val in row.items():
            if col not in df.columns:
                df[col] = ""
            # Only update if current value is empty/NaN
            current_val = df.at[idx, col]
            if pd.isna(current_val) or str(current_val).strip() == "":
                df.at[idx, col] = val
        return df
    else:
        # Append new row
        for col in row.keys():
            if col not in df.columns:
                df[col] = ""
        return pd.concat([df, pd.DataFrame([row])], ignore_index=True)


def log_jsonl(log_path: str, obj: Dict[str, Any]):
    """Append JSON object to JSONL log file."""
    os.makedirs(os.path.dirname(log_path), exist_ok=True)
    with open(log_path, "a", encoding="utf-8") as f:
        f.write(json.dumps(obj, ensure_ascii=False) + "\n")


def search_openalex(
    query: str,
    year_from: int,
    max_n: int,
    require_oa: bool,
    require_peer_review: bool,
    tags: List[str]
) -> List[Candidate]:
    """
    Search for papers via OpenAlex API.

    Args:
        query: Search query string
        year_from: Minimum publication year
        max_n: Maximum results to return
        require_oa: Only return open access papers
        require_peer_review: Use journal-article as proxy for peer review
        tags: Tags to apply to all results

    Returns:
        List of Candidate objects
    """
    # Build filter string
    filters = [f"from_publication_date:{year_from}-01-01"]
    if require_peer_review:
        filters.append("type:journal-article")

    params = {
        "search": query,
        "per-page": min(max_n, 200),
        "filter": ",".join(filters),
    }

    try:
        r = requests.get(OPENALEX_URL, params=params, timeout=60)
        r.raise_for_status()
        data = r.json()
    except Exception as e:
        print(f"OpenAlex search failed for '{query}': {e}")
        return []

    candidates = []

    for work in data.get("results", []):
        # Extract metadata
        year = work.get("publication_year")
        title = work.get("title") or ""
        doi = work.get("doi") or ""

        # Venue
        host_venue = work.get("host_venue") or work.get("primary_location") or {}
        venue = host_venue.get("display_name") or ""

        # Authors
        authorships = work.get("authorships") or []
        authors = ", ".join([
            a["author"]["display_name"]
            for a in authorships[:5]
            if a.get("author")
        ])

        # Open access
        oa_info = work.get("open_access") or {}
        is_oa = oa_info.get("is_oa", False)

        if require_oa and not is_oa:
            continue

        # PDF URL
        pdf_url = None
        primary_location = work.get("primary_location") or {}
        if primary_location.get("pdf_url"):
            pdf_url = primary_location["pdf_url"]

        # Landing page
        landing_url = primary_location.get("landing_page_url") or work.get("id")

        # URL or DOI (prefer DOI)
        url_or_doi = doi if doi else landing_url

        # Relevance note
        relevance_note = f"OpenAlex work; {oa_info.get('oa_status', 'unknown')} access"

        candidates.append(Candidate(
            kind="paper",
            title=title,
            year=year,
            authors=authors,
            venue=venue,
            source_type="paper",
            url_or_doi=url_or_doi,
            pdf_url=pdf_url,
            landing_url=landing_url,
            provider_id=work.get("id"),
            tags=tags,
            relevance_note=relevance_note
        ))

    return candidates


def search_courtlistener(
    query: str,
    max_n: int,
    tags: List[str],
    api_key: Optional[str] = None
) -> List[Candidate]:
    """
    Search for legal documents via CourtListener API.

    Args:
        query: Search query string
        max_n: Maximum results to return
        tags: Tags to apply to all results
        api_key: Optional API key for higher rate limits

    Returns:
        List of Candidate objects
    """
    headers = {"User-Agent": "PRP-Acquirer/1.0 (Educational Research)"}
    if api_key:
        headers["Authorization"] = f"Token {api_key}"

    params = {
        "q": query,
        "type": "o",  # opinions
        "page_size": min(max_n, 100),
    }

    try:
        r = requests.get(COURTLISTENER_SEARCH_URL, params=params, headers=headers, timeout=60)
        r.raise_for_status()
        data = r.json()
    except Exception as e:
        print(f"CourtListener search failed for '{query}': {e}")
        return []

    candidates = []

    for item in data.get("results", []):
        # Title (case name)
        title = item.get("caseName") or item.get("caseNameShort") or "court_document"

        # Year from date filed
        year = None
        if item.get("dateFiled"):
            try:
                year = int(item["dateFiled"][:4])
            except:
                pass

        # Court as author/venue
        court = item.get("court") or ""

        # Canonical URL
        abs_url = item.get("absolute_url") or ""
        landing_url = "https://www.courtlistener.com" + abs_url if abs_url.startswith("/") else abs_url

        # Note: CourtListener doesn't always expose direct PDF URLs in search results
        # Would need to fetch detail endpoint for PDF link
        pdf_url = None

        relevance_note = f"CourtListener opinion; {court}"

        candidates.append(Candidate(
            kind="law",
            title=title,
            year=year,
            authors=court,
            venue=court,
            source_type="court_order",
            url_or_doi=landing_url,
            pdf_url=pdf_url,
            landing_url=landing_url,
            provider_id=str(item.get("id") or ""),
            tags=tags,
            relevance_note=relevance_note
        ))

    return candidates


def process_candidate(
    candidate: Candidate,
    out_dir: str,
    dedupe_index: DedupeIndex,
    log_path: str,
    dry_run: bool = False
) -> Optional[Dict[str, Any]]:
    """
    Process a single candidate: check duplicates, download, prepare manifest row.

    Args:
        candidate: Candidate to process
        out_dir: Output directory for downloads
        dedupe_index: Deduplication index
        log_path: Path to log file
        dry_run: If True, don't actually download

    Returns:
        Manifest row dict if successful, None if skipped/failed
    """
    # Check DOI duplicate
    doi = normalize_doi(candidate.url_or_doi) if "10." in candidate.url_or_doi else ""
    if doi and dedupe_index.has_doi(doi):
        log_jsonl(log_path, {
            "action": "SKIPPED_DUP",
            "kind": candidate.kind,
            "reason": "doi_exists",
            "doi": doi,
            "title": candidate.title
        })
        return None

    # Check URL duplicate
    if dedupe_index.has_url(candidate.url_or_doi):
        log_jsonl(log_path, {
            "action": "SKIPPED_DUP",
            "kind": candidate.kind,
            "reason": "url_exists",
            "url": candidate.url_or_doi,
            "title": candidate.title
        })
        return None

    if dry_run:
        print(f"[DRY RUN] Would download: {candidate.title}")
        return None

    # Download file
    try:
        download_url = candidate.pdf_url or candidate.landing_url
        filename_base = slugify(f"{candidate.title}_{candidate.year or ''}")[:80]
        temp_path = os.path.join(out_dir, filename_base)

        raw_path = download_file(download_url, temp_path)

        # Check SHA256 duplicate
        file_hash = sha256_file(raw_path)
        if dedupe_index.has_sha256(file_hash):
            os.remove(raw_path)
            log_jsonl(log_path, {
                "action": "SKIPPED_DUP",
                "kind": candidate.kind,
                "reason": "sha256_exists",
                "title": candidate.title,
                "hash": file_hash
            })
            return None

        # Add to dedupe index
        dedupe_index.add_sha256(file_hash)
        if doi:
            dedupe_index.add_doi(doi)
        dedupe_index.add_url(candidate.url_or_doi)

        # Generate source_id
        source_id = generate_source_id(
            candidate.title,
            candidate.authors,
            candidate.year,
            dedupe_index.source_ids
        )
        dedupe_index.add_source_id(source_id)

        # Prepare manifest row
        row = {
            "source_id": source_id,
            "title": candidate.title,
            "authors": candidate.authors,
            "year": candidate.year or "",
            "source_type": candidate.source_type,
            "venue": candidate.venue,
            "url_or_doi": candidate.url_or_doi,
            "raw_path": raw_path,
            "processed_path": "",
            "tags": ",".join(candidate.tags),
            "relevance_note": candidate.relevance_note,
        }

        log_jsonl(log_path, {
            "action": "DOWNLOADED",
            "kind": candidate.kind,
            "title": candidate.title,
            "source_id": source_id,
            "raw_path": raw_path,
            "url_or_doi": candidate.url_or_doi,
            "sha256": file_hash
        })

        return row

    except Exception as e:
        log_jsonl(log_path, {
            "action": "FAILED",
            "kind": candidate.kind,
            "title": candidate.title,
            "url": download_url if 'download_url' in locals() else candidate.url_or_doi,
            "error": str(e)
        })
        return None


def main():
    parser = argparse.ArgumentParser(description="Auto-acquire legal research sources")
    parser.add_argument("--config", default="config/acquire.yaml", help="Config file path")
    parser.add_argument("--dry-run", action="store_true", help="Preview without downloading")
    args = parser.parse_args()

    # Load config
    with open(args.config, "r", encoding="utf-8") as f:
        cfg = yaml.safe_load(f)

    out_dir = cfg["out_dir"]
    manifest_path = cfg["manifest_path"]
    log_dir = cfg["log_dir"]
    log_path = os.path.join(log_dir, f"acquire_{time.strftime('%Y%m%d_%H%M%S')}.jsonl")

    print(f"=== PRP Auto-Acquisition ===")
    print(f"Config: {args.config}")
    print(f"Output: {out_dir}")
    print(f"Manifest: {manifest_path}")
    print(f"Log: {log_path}")
    if args.dry_run:
        print("MODE: DRY RUN (no downloads)")
    print()

    # Log config snapshot
    log_jsonl(log_path, {
        "action": "CONFIG_SNAPSHOT",
        "config": cfg,
        "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
        "dry_run": args.dry_run
    })

    # Load manifest and build dedupe index
    print("Loading existing manifest...")
    df = load_manifest(manifest_path)
    print(f"Existing entries: {len(df)}")

    print("Building deduplication index...")
    dedupe_index = build_dedupe_index(df, out_dir)
    print(f"  - {len(dedupe_index.dois)} DOIs")
    print(f"  - {len(dedupe_index.urls)} URLs")
    print(f"  - {len(dedupe_index.sha256s)} SHA256 hashes")
    print(f"  - {len(dedupe_index.source_ids)} source IDs")
    print()

    new_rows = []

    # Process papers
    papers_cfg = cfg.get("papers", {})
    if papers_cfg:
        print(f"=== Searching for Papers (OpenAlex) ===")
        for query in papers_cfg.get("queries", []):
            print(f"\nQuery: {query}")

            candidates = search_openalex(
                query=query,
                year_from=int(papers_cfg.get("year_from", 2018)),
                max_n=int(papers_cfg.get("max_per_query", 20)),
                require_oa=bool(papers_cfg.get("require_open_access", True)),
                require_peer_review=bool(papers_cfg.get("require_peer_review_proxy", True)),
                tags=papers_cfg.get("tags", []),
            )

            print(f"Found {len(candidates)} candidates")

            for candidate in tqdm(candidates, desc=f"Processing"):
                row = process_candidate(
                    candidate, out_dir, dedupe_index, log_path, dry_run=args.dry_run
                )
                if row:
                    new_rows.append(row)

    # Process legal documents
    law_cfg = cfg.get("law", {})
    if law_cfg:
        print(f"\n=== Searching for Legal Documents (CourtListener) ===")
        api_key = os.environ.get("COURTLISTENER_API_KEY")
        if not api_key:
            print("Warning: COURTLISTENER_API_KEY not set (rate limits may apply)")

        for query in law_cfg.get("queries", []):
            print(f"\nQuery: {query}")

            candidates = search_courtlistener(
                query=query,
                max_n=int(law_cfg.get("max_per_query", 20)),
                tags=law_cfg.get("tags", []),
                api_key=api_key
            )

            print(f"Found {len(candidates)} candidates")

            for candidate in tqdm(candidates, desc=f"Processing"):
                row = process_candidate(
                    candidate, out_dir, dedupe_index, log_path, dry_run=args.dry_run
                )
                if row:
                    new_rows.append(row)

    # Update manifest
    if new_rows and not args.dry_run:
        print(f"\n=== Updating Manifest ===")
        print(f"Adding {len(new_rows)} new entries...")

        for row in new_rows:
            df = upsert_manifest(df, row)
            log_jsonl(log_path, {
                "action": "MANIFEST_UPSERT",
                "source_id": row["source_id"],
                "url_or_doi": row["url_or_doi"]
            })

        # Save manifest
        os.makedirs(os.path.dirname(manifest_path), exist_ok=True)
        df.to_csv(manifest_path, index=False)
        print(f"✓ Manifest saved: {manifest_path}")
        print(f"  Total entries: {len(df)} (was {len(df) - len(new_rows)})")

    # Summary
    print(f"\n=== Summary ===")
    print(f"New entries: {len(new_rows)}")
    print(f"Log file: {log_path}")

    if not args.dry_run and new_rows:
        print(f"\n✓ Next step: Rebuild index with new sources")
        print(f"  python -m src.ingest.build_index")

    log_jsonl(log_path, {
        "action": "SUMMARY",
        "new_entries": len(new_rows),
        "total_entries": len(df),
        "dry_run": args.dry_run
    })


if __name__ == "__main__":
    main()
