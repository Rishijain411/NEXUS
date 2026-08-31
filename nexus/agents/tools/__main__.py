"""NEXUS Tool Layer Verification CLI.

Entry point: python -m nexus.agents.tools --test-all
Executes all 12 tools and verifies they return valid ToolResult envelopes.
"""

from __future__ import annotations

import argparse
import sys
from datetime import datetime, timezone

from nexus.agents.tools.registry import (
    TOOL_REGISTRY,
    get_asset,
    get_asset_risk,
    get_data_quality,
    get_dependency_graph,
    get_inventory,
    get_model_metadata,
    get_prediction_provenance,
    get_transport_status,
    get_weather,
    run_cascade_scenario,
    run_power_simulation,
    search_evidence,
)
from nexus.graph.fixtures import FIXTURE_MINES


def test_all_tools() -> bool:
    """Execute all 12 tools with sample inputs and verify validity."""
    print("=" * 65)
    print("NEXUS Tool Layer Verification (M16 Gate)")
    print("=" * 65)
    print()

    tests = [
        ("get_asset", lambda: get_asset("plant-0000")),
        ("get_asset_risk", lambda: get_asset_risk("plant-0000")),
        ("get_weather", lambda: get_weather("plant-0000", days_back=7)),
        ("get_inventory", lambda: get_inventory("plant-0000", days_back=14)),
        ("get_transport_status", lambda: get_transport_status("plant-0000")),
        ("get_dependency_graph", lambda: get_dependency_graph("plant-0000", depth=2)),
        (
            "run_cascade_scenario",
            lambda: run_cascade_scenario({
                "node_id": str(FIXTURE_MINES[0].id),
                "disruption_type": "SUPPLY_REDUCTION",
                "magnitude": 0.8,
                "duration_days": 4.0,
            }),
        ),
        (
            "run_power_simulation",
            lambda: run_power_simulation({
                "generation_changes": {"plant-0000": 0.5},
                "demand_mw": 26500.0,
            }),
        ),
        ("search_evidence", lambda: search_evidence("critical coal stock norms", top_k=3)),
        ("get_model_metadata", lambda: get_model_metadata()),
        ("get_data_quality", lambda: get_data_quality()),
        ("get_prediction_provenance", lambda: get_prediction_provenance("plant-0000")),
    ]

    all_passed = True

    for name, fn in tests:
        try:
            res = fn()
            assert res.tool_name == name, f"Mismatch tool_name: {res.tool_name} != {name}"
            assert res.tool_call_id.startswith("tool_"), f"Invalid tool_call_id: {res.tool_call_id}"
            assert res.called_at.tzinfo is not None, "Timestamp not UTC!"
            assert isinstance(res.result, dict), "Result not a dictionary!"
            assert res.is_synthetic_data is True, "INV-003 violation: is_synthetic_data must be True in fixture mode!"
            print(f"  [PASS] {name:<26} -> tool_call_id: {res.tool_call_id} (warnings: {len(res.warnings)})")
        except Exception as e:
            print(f"  [FAIL] {name:<26} -> ERROR: {e}")
            all_passed = False

    print()
    if all_passed:
        print("[PASS] All 12 deterministic tools verified successfully.")
    else:
        print("[FAIL] One or more tools failed verification.")

    return all_passed


def main() -> None:
    parser = argparse.ArgumentParser(description="NEXUS Tool Layer CLI")
    parser.add_argument("--test-all", action="store_true", help="Test all 12 registered tools")
    args = parser.parse_args()

    if args.test_all:
        success = test_all_tools()
        sys.exit(0 if success else 1)
    else:
        print("Registered tools:")
        for name in TOOL_REGISTRY:
            print(f"  - {name}")
        print("\nRun with --test-all to execute verification.")


if __name__ == "__main__":
    main()
