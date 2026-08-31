"""NEXUS RAG Evidence Search CLI.

Demo command: python -m nexus.rag.search --query "coal stock critical threshold"
"""

from __future__ import annotations

import argparse
import sys

from nexus.rag.retriever import get_evidence_retriever


def search_cli(query: str, top_k: int = 5) -> int:
    """Execute evidence search and print cited chunks with scores."""
    print("=" * 65)
    print("NEXUS Evidence Retriever (M17 Gate)")
    print(f"Query: '{query}' (top_k={top_k})")
    print("=" * 65)
    print()

    retriever = get_evidence_retriever()
    results = retriever.search(query=query, top_k=top_k)

    if not results:
        print("[WARN] No evidence chunks matched the query above similarity threshold.")
        return 0

    for i, res in enumerate(results, 1):
        chunk = res.chunk
        synth_badge = "[SYNTHETIC]" if chunk.is_synthetic else "[REGULATORY]"
        print(f"--- Result #{i} (Score: {res.similarity_score:.4f}) {synth_badge} ---")
        print(f"  Chunk ID   : {chunk.chunk_id}")
        print(f"  Title      : {chunk.title}")
        print(f"  Publisher  : {chunk.publisher}")
        print(f"  Date       : {chunk.publication_date or 'N/A'}")
        print(f"  Section    : {chunk.section}")
        print(f"  Content    : {chunk.content[:220]}...")
        if res.freshness_warning:
            print(f"  [Warning]  : {res.freshness_warning}")
        print()

    print(f"[PASS] Successfully retrieved {len(results)} cited document chunks.")
    return 0


def main() -> None:
    parser = argparse.ArgumentParser(description="NEXUS RAG Evidence Search")
    parser.add_argument("--query", type=str, default="coal stock critical threshold", help="Query string to search")
    parser.add_argument("--top-k", type=int, default=5, help="Number of chunks to return")
    args = parser.parse_args()

    sys.exit(search_cli(args.query, args.top_k))


if __name__ == "__main__":
    main()
