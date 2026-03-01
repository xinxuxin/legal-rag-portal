"""
run_eval.py – Run evaluation over 20+ queries, compute metrics, save logs.

Usage:
    python -m src.eval.run_eval                    # full eval with reranking
    python -m src.eval.run_eval --no-rerank        # baseline without reranking
    python -m src.eval.run_eval --mode vector      # vector-only retrieval
"""
from __future__ import annotations

import argparse
import json
import datetime
from pathlib import Path

import jsonlines
from tqdm import tqdm

from src.config import (
    LOGS_DIR, EVAL_DIR, GENERATION_MODEL, OUTPUTS_DIR,
)
from src.rag.generate import rag_answer
from src.eval.metrics import compute_all_metrics


QUERIES_PATH = EVAL_DIR / "queries.jsonl"


def load_queries() -> list[dict]:
    """Load evaluation queries from queries.jsonl."""
    queries = []
    with jsonlines.open(QUERIES_PATH) as reader:
        for q in reader:
            queries.append(q)
    return queries


def run_evaluation(
    model: str = GENERATION_MODEL,
    retrieval_mode: str = "hybrid",
    use_rerank: bool = True,
    output_tag: str = "",
) -> dict:
    """
    Run the full evaluation pipeline.

    Returns summary dict with aggregate metrics and per-query results.
    """
    queries = load_queries()
    print(f"Loaded {len(queries)} evaluation queries")
    print(f"Model: {model} | Retrieval: {retrieval_mode} | Rerank: {use_rerank}")
    print("=" * 60)

    timestamp = datetime.datetime.now(datetime.timezone.utc).isoformat()
    run_id = f"eval_{retrieval_mode}_{'rerank' if use_rerank else 'norerank'}_{timestamp[:19].replace(':', '')}"

    results = []
    total_groundedness = 0
    total_citation_precision = 0

    for q in tqdm(queries, desc="Evaluating"):
        query_id = q["query_id"]
        query_text = q["query"]
        query_type = q["type"]
        expected_sources = q.get("expected_sources", [])

        try:
            # Run RAG pipeline
            rag_result = rag_answer(
                query=query_text,
                model=model,
                retrieval_mode=retrieval_mode,
                use_rerank=use_rerank,
                log=False,  # we'll log separately
            )

            # Compute metrics
            # Build context chunks with text for metric calculation
            from src.rag.retrieve import get_retriever
            from src.rag.rerank import get_reranker
            from src.config import RETRIEVAL_TOP_K, RERANK_TOP_K, MAX_CONTEXT_CHUNKS

            retriever = get_retriever(mode=retrieval_mode)
            raw_results = retriever.search(query_text, top_k=RETRIEVAL_TOP_K)

            if use_rerank and raw_results:
                reranker = get_reranker()
                reranked = reranker.rerank(query_text, raw_results, top_k=RERANK_TOP_K)
            else:
                reranked = raw_results[:RERANK_TOP_K]

            context_chunks = [meta for meta, _ in reranked[:MAX_CONTEXT_CHUNKS]]

            metrics = compute_all_metrics(
                answer=rag_result["answer"],
                context_chunks=context_chunks,
                expected_sources=expected_sources,
            )

            entry = {
                "query_id": query_id,
                "query": query_text,
                "query_type": query_type,
                "expected_sources": expected_sources,
                "answer": rag_result["answer"],
                "context_chunks": rag_result["context_chunks"],
                "grounding_report": rag_result["grounding_report"],
                "metrics": metrics,
                "model": model,
                "retrieval_mode": retrieval_mode,
                "use_rerank": use_rerank,
                "timestamp": rag_result["timestamp"],
                "error": None,
            }

            total_groundedness += metrics["groundedness"]["groundedness_score"]
            total_citation_precision += metrics["citation_precision"]["citation_precision_score"]

        except Exception as e:
            entry = {
                "query_id": query_id,
                "query": query_text,
                "query_type": query_type,
                "expected_sources": expected_sources,
                "answer": None,
                "context_chunks": [],
                "grounding_report": None,
                "metrics": None,
                "model": model,
                "retrieval_mode": retrieval_mode,
                "use_rerank": use_rerank,
                "timestamp": timestamp,
                "error": str(e),
            }
            print(f"  ERROR on {query_id}: {e}")

        results.append(entry)

    # Compute aggregate metrics
    n_success = sum(1 for r in results if r["error"] is None)
    avg_groundedness = total_groundedness / n_success if n_success > 0 else 0
    avg_citation_precision = total_citation_precision / n_success if n_success > 0 else 0

    summary = {
        "run_id": run_id,
        "model": model,
        "retrieval_mode": retrieval_mode,
        "use_rerank": use_rerank,
        "timestamp": timestamp,
        "total_queries": len(queries),
        "successful_queries": n_success,
        "failed_queries": len(queries) - n_success,
        "avg_groundedness": round(avg_groundedness, 2),
        "avg_citation_precision": round(avg_citation_precision, 2),
        "avg_overall": round((avg_groundedness + avg_citation_precision) / 2, 2),
    }

    # Score breakdown by query type
    for qtype in ["direct", "synthesis", "edge"]:
        type_results = [r for r in results if r["query_type"] == qtype and r["error"] is None]
        if type_results:
            g_scores = [r["metrics"]["groundedness"]["groundedness_score"] for r in type_results]
            c_scores = [r["metrics"]["citation_precision"]["citation_precision_score"] for r in type_results]
            summary[f"{qtype}_avg_groundedness"] = round(sum(g_scores) / len(g_scores), 2)
            summary[f"{qtype}_avg_citation_precision"] = round(sum(c_scores) / len(c_scores), 2)

    # Save eval log
    eval_log_path = LOGS_DIR / "eval_runs.jsonl"
    with jsonlines.open(eval_log_path, mode="a") as writer:
        for r in results:
            writer.write({**r, "run_id": run_id})

    # Save summary
    summary_path = OUTPUTS_DIR / f"{run_id}_summary.json"
    with open(summary_path, "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2, ensure_ascii=False)

    # Print summary
    print("\n" + "=" * 60)
    print("EVALUATION SUMMARY")
    print("=" * 60)
    print(f"Run ID: {run_id}")
    print(f"Queries: {summary['total_queries']} ({summary['successful_queries']} OK, {summary['failed_queries']} errors)")
    print(f"Avg Groundedness:       {summary['avg_groundedness']:.2f} / 4.00")
    print(f"Avg Citation Precision: {summary['avg_citation_precision']:.2f} / 4.00")
    print(f"Avg Overall:            {summary['avg_overall']:.2f} / 4.00")
    print()
    for qtype in ["direct", "synthesis", "edge"]:
        g = summary.get(f"{qtype}_avg_groundedness", "N/A")
        c = summary.get(f"{qtype}_avg_citation_precision", "N/A")
        print(f"  {qtype:10s}: groundedness={g}, citation_precision={c}")
    print(f"\nLogs:    {eval_log_path}")
    print(f"Summary: {summary_path}")

    # Identify failure cases (score <= 2 on any metric)
    failures = []
    for r in results:
        if r["error"] is not None:
            failures.append({"query_id": r["query_id"], "reason": f"Error: {r['error']}"})
        elif r["metrics"]:
            if (r["metrics"]["groundedness"]["groundedness_score"] <= 2 or
                    r["metrics"]["citation_precision"]["citation_precision_score"] <= 2):
                failures.append({
                    "query_id": r["query_id"],
                    "query_type": r["query_type"],
                    "groundedness": r["metrics"]["groundedness"]["groundedness_score"],
                    "citation_precision": r["metrics"]["citation_precision"]["citation_precision_score"],
                    "reason": _diagnose_failure(r),
                })

    if failures:
        print(f"\n--- FAILURE CASES ({len(failures)}) ---")
        for f in failures[:5]:
            print(f"  {f['query_id']}: {f['reason']}")

    return {"summary": summary, "results": results, "failures": failures}


def _diagnose_failure(result: dict) -> str:
    """Generate a short diagnosis for a failure case."""
    metrics = result["metrics"]
    reasons = []

    if metrics["groundedness"]["invalid_citations"] > 0:
        reasons.append("hallucinated citations")
    if metrics["groundedness"]["total_citations"] == 0:
        if not metrics["groundedness"]["has_refusal"]:
            reasons.append("no citations and no refusal")
    if metrics["citation_precision"].get("spurious_source_citations", 0) > 0:
        reasons.append("citations from unexpected sources")
    if metrics["groundedness"]["groundedness_score"] <= 2:
        reasons.append("low grounding")

    return "; ".join(reasons) if reasons else "unknown"


def main():
    parser = argparse.ArgumentParser(description="Run RAG evaluation")
    parser.add_argument("--model", default=GENERATION_MODEL)
    parser.add_argument("--mode", default="hybrid", choices=["vector", "bm25", "hybrid"])
    parser.add_argument("--no-rerank", action="store_true")
    args = parser.parse_args()

    run_evaluation(
        model=args.model,
        retrieval_mode=args.mode,
        use_rerank=not args.no_rerank,
    )


if __name__ == "__main__":
    main()
