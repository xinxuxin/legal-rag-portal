"""
parse.py – Convert raw PDF/HTML/TXT sources into structured JSON.

Each source produces a JSON file with:
  - source_id, title, authors, year
  - pages: list of {page_num, text, sections[]}

Supports: PDF (via pdfplumber), plain text, and HTML.
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Optional

import pdfplumber

from src.config import RAW_DIR, SOURCES_DIR, MANIFEST_PATH


# ── Section heading patterns ────────────────────────────────────────────
# Academic papers
ACADEMIC_SECTION_RE = re.compile(
    r"^(?:\d+\.?\s+)?"  # optional numbering
    r"(Abstract|Introduction|Background|Related Work|Methodology|Method|Methods|"
    r"Approach|Experiment|Experiments|Results|Discussion|Conclusion|Conclusions|"
    r"Limitations|Future Work|References|Acknowledgment|Acknowledgments|Appendix)",
    re.IGNORECASE,
)

# Legal contracts (NDA, etc.)
CONTRACT_SECTION_RE = re.compile(
    r"^(?:Section|Article|Clause|SECTION|ARTICLE)\s+\d+",
    re.IGNORECASE,
)

# Court orders
COURT_SECTION_RE = re.compile(
    r"^(?:I{1,3}V?|V?I{0,3})\.\s+|"  # Roman numeral sections
    r"^(?:BACKGROUND|FINDINGS|DISCUSSION|ORDER|CONCLUSION|SANCTIONS)",
    re.IGNORECASE,
)


def detect_section(line: str, source_type: str) -> Optional[str]:
    """Try to detect if a line is a section heading."""
    line_stripped = line.strip()
    if not line_stripped or len(line_stripped) > 120:
        return None

    if source_type == "contract":
        m = CONTRACT_SECTION_RE.match(line_stripped)
        if m:
            return line_stripped
    elif source_type == "court_order":
        m = COURT_SECTION_RE.match(line_stripped)
        if m:
            return line_stripped

    # Always try academic patterns
    m = ACADEMIC_SECTION_RE.match(line_stripped)
    if m:
        return line_stripped

    # Heuristic: short ALL-CAPS line likely a heading
    if line_stripped.isupper() and len(line_stripped) < 80 and len(line_stripped.split()) <= 8:
        return line_stripped

    return None


def parse_pdf(pdf_path: Path, source_id: str, source_type: str = "paper") -> dict:
    """Parse a PDF file into structured pages with section detection."""
    pages = []
    with pdfplumber.open(pdf_path) as pdf:
        for i, page in enumerate(pdf.pages):
            text = page.extract_text() or ""
            lines = text.split("\n")

            # Detect sections on this page
            sections = []
            for line in lines:
                heading = detect_section(line, source_type)
                if heading:
                    sections.append(heading)

            pages.append({
                "page_num": i + 1,
                "text": text,
                "sections": sections,
            })

    return {
        "source_id": source_id,
        "format": "pdf",
        "total_pages": len(pages),
        "pages": pages,
    }


def parse_text(txt_path: Path, source_id: str, source_type: str = "paper") -> dict:
    """Parse a plain text file into a single-page structure."""
    text = txt_path.read_text(encoding="utf-8", errors="replace")
    lines = text.split("\n")
    sections = []
    for line in lines:
        heading = detect_section(line, source_type)
        if heading:
            sections.append(heading)

    return {
        "source_id": source_id,
        "format": "txt",
        "total_pages": 1,
        "pages": [{
            "page_num": 1,
            "text": text,
            "sections": sections,
        }],
    }


def parse_source(raw_path: Path, source_id: str, source_type: str = "paper") -> dict:
    """Dispatch to the right parser based on file extension."""
    suffix = raw_path.suffix.lower()
    if suffix == ".pdf":
        return parse_pdf(raw_path, source_id, source_type)
    elif suffix in (".txt", ".md", ".html"):
        return parse_text(raw_path, source_id, source_type)
    else:
        raise ValueError(f"Unsupported file type: {suffix} for {raw_path}")


def parse_all_sources():
    """Parse every source listed in data_manifest.csv."""
    import csv

    if not MANIFEST_PATH.exists():
        print(f"ERROR: Manifest not found at {MANIFEST_PATH}")
        return

    with open(MANIFEST_PATH, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        rows = list(reader)

    print(f"Found {len(rows)} sources in manifest.")

    for row in rows:
        source_id = row["source_id"].strip()
        raw_path = Path(row["raw_path"].strip())

        # Resolve relative to project root
        if not raw_path.is_absolute():
            raw_path = MANIFEST_PATH.parent.parent / raw_path

        if not raw_path.exists():
            print(f"  SKIP {source_id}: raw file not found at {raw_path}")
            continue

        source_type = row.get("source_type", "paper").strip()
        out_path = SOURCES_DIR / f"{source_id}.json"

        try:
            parsed = parse_source(raw_path, source_id, source_type)
            # Merge metadata from manifest
            parsed["title"] = row.get("title", "").strip()
            parsed["authors"] = row.get("authors", "").strip()
            parsed["year"] = row.get("year", "").strip()
            parsed["source_type"] = source_type

            with open(out_path, "w", encoding="utf-8") as fout:
                json.dump(parsed, fout, ensure_ascii=False, indent=2)
            print(f"  OK  {source_id} -> {out_path.name} ({parsed['total_pages']} pages)")
        except Exception as e:
            print(f"  ERR {source_id}: {e}")

    print("Parsing complete.")


if __name__ == "__main__":
    parse_all_sources()
