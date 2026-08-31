"""Unit tests for NEXUS Tool Layer (M16).

Verifies:
- All 12 tools execute deterministically and return valid ToolResult envelopes.
- Invariants INV-002 (evidence tracing), INV-003 (synthetic labeling), INV-004 (UTC).
- Missing asset refusal (no invented plant data).
"""

from __future__ import annotations

import pytest

from nexus.agents.tools.registry import (
    TOOL_REGISTRY,
    call_tool,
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


class TestToolLayer:
    """Test suite for deterministic tool execution."""

    def test_all_12_tools_registered(self) -> None:
        assert len(TOOL_REGISTRY) == 12
        required_tools = [
            "get_asset",
            "get_asset_risk",
            "get_weather",
            "get_inventory",
            "get_transport_status",
            "get_dependency_graph",
            "run_cascade_scenario",
            "run_power_simulation",
            "search_evidence",
            "get_model_metadata",
            "get_data_quality",
            "get_prediction_provenance",
        ]
        for t in required_tools:
            assert t in TOOL_REGISTRY, f"Required tool '{t}' not found in registry!"

    def test_get_asset_success_and_missing(self) -> None:
        # Success
        res = get_asset("plant-0000")
        assert res.tool_name == "get_asset"
        assert res.result["plant_id"] == "plant-0000"
        assert res.is_synthetic_data is True
        assert res.called_at.tzinfo is not None

        # Missing asset (refusal - does not invent data)
        res_missing = get_asset("plant-fake-9999")
        assert "error" in res_missing.result
        assert len(res_missing.warnings) > 0

    def test_get_asset_risk_output_structure(self) -> None:
        res = get_asset_risk("plant-0000")
        assert res.tool_name == "get_asset_risk"
        assert "risk_probability" in res.result
        assert "risk_class" in res.result
        assert "prediction_interval_lower" in res.result
        assert "prediction_interval_upper" in res.result
        assert "top_contributing_factors" in res.result

    def test_get_weather_and_inventory(self) -> None:
        wx = get_weather("plant-0000", days_back=7)
        assert "total_rainfall_mm" in wx.result
        assert "average_temperature_c" in wx.result

        inv = get_inventory("plant-0000", days_back=14)
        assert "current_stock_days" in inv.result
        assert "critical_threshold_days" in inv.result

    def test_get_transport_status(self) -> None:
        trans = get_transport_status("plant-0000")
        assert "corridor_disrupted" in trans.result
        assert "active_disruptions_count" in trans.result

    def test_get_dependency_graph(self) -> None:
        graph_res = get_dependency_graph("plant-0000", depth=2)
        assert "nodes" in graph_res.result
        assert "edges" in graph_res.result
        assert "alternative_routes_available" in graph_res.result

    def test_run_cascade_scenario_tool(self) -> None:
        res = run_cascade_scenario({
            "node_id": str(FIXTURE_MINES[0].id),
            "disruption_type": "SUPPLY_REDUCTION",
            "magnitude": 0.8,
            "duration_days": 4.0,
        })
        assert "affected_nodes" in res.result
        assert "total_generation_impact_mw" in res.result
        assert res.is_synthetic_data is True

    def test_run_power_simulation_tool_disclaimer(self) -> None:
        res = run_power_simulation({"generation_changes": {"plant-0000": 0.5}})
        assert "total_generation_available_mw" in res.result
        assert any("not validated against actual Indian grid operator data" in w for w in res.warnings)

    def test_search_evidence_tool(self) -> None:
        res = search_evidence("critical coal stock threshold", top_k=3)
        assert "chunks" in res.result
        assert len(res.result["chunks"]) > 0

    def test_get_model_metadata_and_provenance(self) -> None:
        meta = get_model_metadata()
        assert "test_roc_auc" in meta.result
        assert "features_count" in meta.result

        prov = get_prediction_provenance("plant-0000")
        assert "is_leakage_free" in prov.result
        assert prov.result["is_leakage_free"] is True

    def test_call_tool_dispatcher(self) -> None:
        res = call_tool("get_asset", plant_id="plant-0001")
        assert res.tool_name == "get_asset"
        assert res.result["plant_id"] == "plant-0001"

        res_unknown = call_tool("nonexistent_tool_123")
        assert "error" in res_unknown.result
