"""NEXUS Agent Investigation CLI.

Demo command: python -m nexus.agents.investigate --plant-id plant-0000 --question "Why did risk increase?"
"""

from __future__ import annotations

import argparse
import sys

from nexus.agents.orchestrator import get_agent_orchestrator


def investigate_cli(plant_id: str, question: str) -> int:
    print("=" * 65)
    print("NEXUS Multi-Agent Investigation (M18 Gate)")
    print(f"Target Plant : {plant_id}")
    print(f"Inquiry      : '{question}'")
    print("=" * 65)
    print()

    orchestrator = get_agent_orchestrator()
    run = orchestrator.investigate(plant_id=plant_id, question=question)

    report = run.final_report

    print(f"Agent Run ID : {run.run_id}")
    print(f"Latency      : {run.latency_ms} ms (Tokens: ~{run.total_tokens})")
    print(f"Agents Used  : {', '.join(run.agents_invoked)}")
    print(f"Tool Calls   : {len(run.tool_calls)} executed")
    print(f"Retrieved Doc: {len(run.retrieved_documents)} cited chunks")
    print()
    print("--- EXECUTIVE SUMMARY ---")
    print(report.summary)
    print()
    print("--- RISK METRICS ---")
    print(f"  Previous Baseline : {report.risk_level_before:.1%}")
    print(f"  Current Assessment: {report.risk_level_after:.1%} ({report.risk_class})")
    print()
    print("--- KEY FEATURE CHANGES ---")
    for f in report.feature_changes:
        print(f"  • {f['feature']:<28}: {f['baseline']} -> {f['current']} (Delta: {f['delta']})")
    print()
    print("--- ATOMIC FACTUAL CLAIMS & CITATIONS (INV-002) ---")
    for i, c in enumerate(report.claims, 1):
        ev_list = [f"{e.type}:{e.tool_call_id or e.chunk_id}" for e in c.evidence]
        ev_str = f"[{', '.join(ev_list)}]" if ev_list else "[UNSUPPORTED]"
        print(f"  [{i}] {c.claim}")
        print(f"      Grounding Evidence: {ev_str}")
    print()
    print("--- UNCERTAINTY STATEMENT ---")
    print(report.uncertainty_statement)
    print()
    print("--- RECOMMENDED INTERVENTION ---")
    print(report.recommended_action)
    print()
    print(f"[PASS] Agent investigation complete. Coverage: {run.evidence_coverage_rate:.1%}, Unsupported: {run.unsupported_claim_rate:.1%}")
    return 0


def main() -> None:
    parser = argparse.ArgumentParser(description="NEXUS Agent Investigation CLI")
    parser.add_argument("--plant-id", type=str, default="plant-0000", help="Target plant ID")
    parser.add_argument("--question", type=str, default="Why did risk increase?", help="Inquiry question")
    args = parser.parse_args()

    sys.exit(investigate_cli(args.plant_id, args.question))


if __name__ == "__main__":
    main()
