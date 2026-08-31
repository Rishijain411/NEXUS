"""NEXUS Graph Validation CLI.

Entry point: python -m nexus.graph.validate --report

Loads the fixture infrastructure graph, runs all validation rules,
and prints a structured report. Exits with code 0 if no CRITICAL
findings, 1 otherwise.
"""

from __future__ import annotations

import argparse
import json
import sys


def main() -> None:
    """Run graph validation and print report."""
    parser = argparse.ArgumentParser(
        description="NEXUS Infrastructure Graph Validator",
    )
    parser.add_argument(
        "--report",
        action="store_true",
        help="Print the full validation report",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Output report as JSON",
    )
    args = parser.parse_args()

    # Import here to avoid circular imports
    from nexus.graph.fixtures import build_fixture_graph
    from nexus.graph.validators import validate_graph

    print("=" * 60)
    print("NEXUS Infrastructure Graph Validation")
    print("=" * 60)
    print()

    # Build fixture graph
    print("Loading fixture graph...")
    graph = build_fixture_graph()
    summary = graph.summary()
    print(f"  Nodes: {summary['total_nodes']}")
    print(f"  Edges: {summary['total_edges']}")
    print(f"  Node types: {summary['node_types']}")
    print(f"  Edge types: {summary['edge_types']}")
    print()

    # Run validation
    print("Running validation rules...")
    report = validate_graph(graph)
    print()

    if args.json:
        print(json.dumps(report.model_dump(mode="json"), indent=2))
    else:
        # Print findings by severity
        for severity in ["CRITICAL", "WARNING", "INFO"]:
            findings = [
                f for f in report.findings
                if f.severity.value == severity
            ]
            if findings:
                print(f"--- {severity} ({len(findings)}) ---")
                for f in findings:
                    node_info = f"  [node: {f.node_id}]" if f.node_id else ""
                    edge_info = (
                        f"  [edge: {f.edge_source} → {f.edge_target}]"
                        if f.edge_source
                        else ""
                    )
                    print(f"  [{f.rule}] {f.message}{node_info}{edge_info}")
                print()

    # Summary
    print("=" * 60)
    print(f"  CRITICAL: {report.critical_count}")
    print(f"  WARNING:  {report.warning_count}")
    print(f"  INFO:     {report.info_count}")
    print()

    if report.passed:
        print("[PASS] VALIDATION PASSED -- 0 critical errors")
        print("=" * 60)
        sys.exit(0)
    else:
        print("[FAIL] VALIDATION FAILED -- critical errors found")
        print("=" * 60)
        sys.exit(1)


if __name__ == "__main__":
    main()
