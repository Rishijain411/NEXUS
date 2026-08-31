"""NEXUS Agent Evaluation CLI.

Demo command: python -m nexus.agents.evaluate --full
Gate: unsupported_claim_rate < 0.05
"""

from __future__ import annotations

import argparse
import sys

from tests.agent.eval.eval_run import run_agent_evaluation


def evaluate_cli(full: bool = True) -> int:
    print("=" * 65)
    print("NEXUS Agent Hallucination Safeguards & Evaluation (M19 Gate)")
    print("=" * 65)
    print()

    summary = run_agent_evaluation()
    metrics = summary["metrics"]

    print(f"Total Questions Evaluated : {summary['total_questions_evaluated']}")
    print(f"Total Claims Verified     : {summary['total_claims_evaluated']}")
    print()
    print("--- BENCHMARK METRICS ---")
    print(f"  • Tool Call Correctness   : {metrics['tool_call_correctness']:.1%}")
    print(f"  • Evidence Coverage       : {metrics['evidence_coverage']:.1%}")
    print(f"  • Unsupported Claim Rate  : {metrics['unsupported_claim_rate']:.1%} (Gate: < 5.0%)")
    print(f"  • Citation Validity Rate  : {metrics['citation_correctness']:.1%}")
    print(f"  • Average Latency         : {metrics['average_latency_ms']} ms")
    print()

    if metrics["unsupported_claim_rate"] < 0.05:
        print("[PASS] Gate Passed: unsupported_claim_rate < 0.05 with mechanical citation verification.")
        return 0
    else:
        print("[FAIL] Gate Failed: unsupported_claim_rate >= 0.05.")
        return 1


def main() -> None:
    parser = argparse.ArgumentParser(description="NEXUS Agent Evaluation CLI")
    parser.add_argument("--full", action="store_true", help="Run full benchmark evaluation")
    args = parser.parse_args()

    sys.exit(evaluate_cli(args.full))


if __name__ == "__main__":
    main()
