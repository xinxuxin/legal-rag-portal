"""
summarize.py – Generate summary tables and failure analysis for the report.

Usage:
    python -m src.eval.summarize
"""
from __future__ import annotations

import json
from pathlib import Path
from collections import defaultdict

import jsonlines
import pandas as pd

from src.config import LOGS_DIR, OUTPUTS_DIR


def load_eval_logs() -> list[dict]:
    """Load all evaluation log entries."""
    eval_log_path = LOGS_DIR / "eval_runs.jsonl"
    if not eval_log_path.exists():
        print("No evaluation logs found. Run eval first.")
        return []

    entries = []
    with jsonlines.open(eval_log_path) as reader:
        for entry in reader:
            entries.append(entry)
    return entries


def generate_results_table(entries: list[dict]) -> pd.DataFrame:
    """Generate a per-query results table."""
    rows = []
    for e in entries:
        if e.get("error"):
            rows.append({
                "run_id": e.get("run_id", ""),
                "query_id": e["query_id"],
                "query_type": e["query_type"],
                "groundedness": "ERROR",
                "citation_precision": "ERROR",
                "overall": "ERROR",
                "num_citations": 0,
                "has_refusal": False,
                "rerank": e.get("use_rerank", False),
            })
        elif e.get("metrics"):
            m = e["metrics"]
            rows.append({
                "run_id": e.get("run_id", ""),
                "query_id": e["query_id"],
                "query_type": e["query_type"],
                "groundedness": m["groundedness"]["groundedness_score"],
                "citation_precision": m["citation_precision"]["citation_precision_score"],
                "overall": m["overall_score"],
                "num_citations": m["groundedness"]["total_citations"],
                "has_refusal": m["groundedness"]["has_refusal"],
                "rerank": e.get("use_rerank", False),
            })

    return pd.DataFrame(rows)


def generate_comparison_table(entries: list[dict]) -> pd.DataFrame:
    """Compare results across different configurations (rerank vs no-rerank)."""
    runs = defaultdict(list)
    for e in entries:
        run_id = e.get("run_id", "unknown")
        runs[run_id].append(e)

    rows = []
    for run_id, run_entries in runs.items():
        success = [e for e in run_entries if e.get("metrics")]
        if not success:
            continue

        g_scores = [e["metrics"]["groundedness"]["groundedness_score"] for e in success]
        c_scores = [e["metrics"]["citation_precision"]["citation_precision_score"] for e in success]

        config = success[0]
        rows.append({
            "run_id": run_id,
            "retrieval_mode": config.get("retrieval_mode", "?"),
            "use_rerank": config.get("use_rerank", "?"),
            "n_queries": len(success),
            "avg_groundedness": round(sum(g_scores) / len(g_scores), 2),
            "avg_citation_precision": round(sum(c_scores) / len(c_scores), 2),
            "avg_overall": round(
                (sum(g_scores) + sum(c_scores)) / (2 * len(g_scores)), 2
            ),
        })

    return pd.DataFrame(rows)


def generate_failure_report(entries: list[dict]) -> str:
    """Generate a detailed failure analysis report."""
    lines = ["# Failure Analysis Report\n"]

    failures = []
    for e in entries:
        if e.get("error"):
            failures.append(e)
        elif e.get("metrics"):
            m = e["metrics"]
            if (m["groundedness"]["groundedness_score"] <= 2 or
                    m["citation_precision"]["citation_precision_score"] <= 2):
                failures.append(e)

    if not failures:
        lines.append("No failure cases detected.\n")
        return "\n".join(lines)

    lines.append(f"Total failure cases: {len(failures)}\n")

    for i, f in enumerate(failures[:10], 1):
        lines.append(f"## Failure Case {i}: {f['query_id']}")
        lines.append(f"- **Query type**: {f['query_type']}")
        lines.append(f"- **Query**: {f['query']}")

        if f.get("error"):
            lines.append(f"- **Error**: {f['error']}")
        else:
            m = f["metrics"]
            lines.append(f"- **Groundedness score**: {m['groundedness']['groundedness_score']}/4")
            lines.append(f"- **Citation precision score**: {m['citation_precision']['citation_precision_score']}/4")
            lines.append(f"- **Citations found**: {m['groundedness']['total_citations']}")
            lines.append(f"- **Invalid citations**: {m['groundedness']['invalid_citations']}")
            lines.append(f"- **Has refusal**: {m['groundedness']['has_refusal']}")

            if m["groundedness"]["invalid_citations"] > 0:
                lines.append("- **Diagnosis**: Hallucinated citations detected")
            elif m["groundedness"]["total_citations"] == 0 and not m["groundedness"]["has_refusal"]:
                lines.append("- **Diagnosis**: No citations and no explicit refusal")
            elif m["citation_precision"].get("spurious_source_citations", 0) > 0:
                lines.append("- **Diagnosis**: Citations from unexpected sources")

        # Show answer snippet
        answer = f.get("answer", "")
        if answer:
            snippet = answer[:300] + "..." if len(answer) > 300 else answer
            lines.append(f"- **Answer snippet**: {snippet}")

        lines.append("")

    return "\n".join(lines)


def main():
    entries = load_eval_logs()
    if not entries:
        return

    # Results table
    results_df = generate_results_table(entries)
    results_path = OUTPUTS_DIR / "eval_results_table.csv"
    results_df.to_csv(results_path, index=False)
    print(f"Results table saved to {results_path}")
    print(results_df.to_string(index=False))
    print()

    # Comparison table
    comparison_df = generate_comparison_table(entries)
    if not comparison_df.empty:
        comp_path = OUTPUTS_DIR / "eval_comparison_table.csv"
        comparison_df.to_csv(comp_path, index=False)
        print(f"Comparison table saved to {comp_path}")
        print(comparison_df.to_string(index=False))
        print()

    # Failure report
    report = generate_failure_report(entries)
    report_path = OUTPUTS_DIR / "failure_analysis.md"
    with open(report_path, "w", encoding="utf-8") as f:
        f.write(report)
    print(f"Failure report saved to {report_path}")


if __name__ == "__main__":
    main()
