"""
generate.py – Main RAG pipeline: query → retrieve → rerank → generate → verify.

This is the core entry point for answering research questions.
"""
from __future__ import annotations

import json
import datetime
from pathlib import Path
from typing import Optional

from src.config import (
    GENERATION_MODEL, OPENAI_API_KEY, ANTHROPIC_API_KEY,
    RETRIEVAL_TOP_K, RERANK_TOP_K, MAX_CONTEXT_CHUNKS,
    TEMPERATURE, MAX_TOKENS, LOGS_DIR,
)
from src.rag.retrieve import get_retriever
from src.rag.rerank import get_reranker
from src.rag.prompts import build_rag_prompt
from src.rag.trust import check_answer_grounding, format_trust_footer


def call_llm(messages: list[dict], model: str = GENERATION_MODEL) -> str:
    """Call the LLM API (OpenAI or Anthropic based on model name)."""
    if model.startswith("claude"):
        import anthropic
        client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)

        # Extract system message
        system_msg = ""
        user_msgs = []
        for m in messages:
            if m["role"] == "system":
                system_msg = m["content"]
            else:
                user_msgs.append(m)

        response = client.messages.create(
            model=model,
            max_tokens=MAX_TOKENS,
            temperature=TEMPERATURE,
            system=system_msg,
            messages=user_msgs,
        )
        return response.content[0].text

    else:
        # OpenAI-compatible
        import openai
        client = openai.OpenAI(api_key=OPENAI_API_KEY)
        response = client.chat.completions.create(
            model=model,
            messages=messages,
            temperature=TEMPERATURE,
            max_tokens=MAX_TOKENS,
        )
        return response.choices[0].message.content


def rag_answer(
    query: str,
    model: str = GENERATION_MODEL,
    retrieval_mode: str = "hybrid",
    use_rerank: bool = True,
    top_k: int = RETRIEVAL_TOP_K,
    rerank_top_k: int = RERANK_TOP_K,
    log: bool = True,
) -> dict:
    """
    Full RAG pipeline: retrieve → rerank → generate → verify.

    Args:
        query: Research question.
        model: LLM model to use for generation.
        retrieval_mode: "vector", "bm25", or "hybrid".
        use_rerank: Whether to apply cross-encoder reranking.
        top_k: Number of chunks to retrieve initially.
        rerank_top_k: Number of chunks after reranking.
        log: Whether to save a log entry.

    Returns:
        Dict with answer, citations, grounding report, and metadata.
    """
    timestamp = datetime.datetime.now(datetime.timezone.utc).isoformat()

    # Step 1: Retrieve
    retriever = get_retriever(mode=retrieval_mode)
    raw_results = retriever.search(query, top_k=top_k)

    # Step 2: Rerank (Enhancement)
    if use_rerank and raw_results:
        reranker = get_reranker()
        reranked = reranker.rerank(query, raw_results, top_k=rerank_top_k)
    else:
        reranked = raw_results[:rerank_top_k]

    # Step 3: Build context chunks
    context_chunks = [meta for meta, _score in reranked[:MAX_CONTEXT_CHUNKS]]

    # Step 4: Generate answer
    messages = build_rag_prompt(query, context_chunks)
    answer = call_llm(messages, model=model)

    # Step 5: Trust verification
    grounding_report = check_answer_grounding(answer, context_chunks)

    # Build result
    result = {
        "query": query,
        "answer": answer,
        "model": model,
        "retrieval_mode": retrieval_mode,
        "use_rerank": use_rerank,
        "context_chunks": [
            {
                "chunk_id": c["chunk_id"],
                "source_id": c["source_id"],
                "locator": c.get("locator", {}),
            }
            for c in context_chunks
        ],
        "grounding_report": grounding_report,
        "timestamp": timestamp,
    }

    # Step 6: Log
    if log:
        log_entry = {
            **result,
            "prompt_version": "phase2_rag_v1",
            "retrieval_top_k": top_k,
            "rerank_top_k": rerank_top_k,
        }
        log_path = LOGS_DIR / "runs.jsonl"
        with open(log_path, "a", encoding="utf-8") as f:
            f.write(json.dumps(log_entry, ensure_ascii=False) + "\n")

    return result


def format_answer(result: dict, show_trust: bool = True) -> str:
    """Format the RAG result for display."""
    parts = []
    parts.append(f"## Question\n{result['query']}\n")
    parts.append(f"## Answer\n{result['answer']}\n")

    # Show retrieved chunks summary
    parts.append("## Retrieved Evidence")
    for c in result["context_chunks"]:
        loc = c.get("locator", {})
        parts.append(
            f"  - {c['chunk_id']} (page {loc.get('page', '?')}, "
            f"section: {loc.get('section', '?')})"
        )

    if show_trust:
        parts.append(format_trust_footer(result["grounding_report"]))

    return "\n".join(parts)


# ── CLI entry point ──────────────────────────────────────────────────────

def main():
    import argparse

    parser = argparse.ArgumentParser(description="RAG Answer Generator")
    parser.add_argument("query", help="Research question to answer")
    parser.add_argument("--model", default=GENERATION_MODEL, help="LLM model name")
    parser.add_argument("--no-rerank", action="store_true", help="Disable reranking")
    parser.add_argument("--mode", default="hybrid", choices=["vector", "bm25", "hybrid"])
    args = parser.parse_args()

    print("Loading retriever...")
    result = rag_answer(
        query=args.query,
        model=args.model,
        retrieval_mode=args.mode,
        use_rerank=not args.no_rerank,
    )

    print(format_answer(result))


if __name__ == "__main__":
    main()
