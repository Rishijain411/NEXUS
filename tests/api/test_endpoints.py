"""FastAPI inference endpoints test suite.

Verifies:
- All 9 endpoints return 200 OK with valid JSON
- Invariant INV-003: every response includes data_mode (e.g., 'fixture')
- Response schemas match contracts and contain required fields
"""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from apps.api.main import app

client = TestClient(app)


def test_health_endpoint() -> None:
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert "data_mode" in data  # INV-003
    assert data["data_mode"] == "fixture"


def test_list_plants_endpoint() -> None:
    response = client.get("/api/v1/plants")
    assert response.status_code == 200
    data = response.json()
    assert "plants" in data
    assert len(data["plants"]) > 0
    assert data["total"] >= 30
    assert "data_mode" in data


def test_get_plant_detail() -> None:
    response = client.get("/api/v1/plants/plant-0000")
    assert response.status_code == 200
    data = response.json()
    assert data["id"] == "plant-0000"
    assert "name" in data
    assert "latitude" in data
    assert "longitude" in data
    assert "data_mode" in data


def test_get_plant_not_found() -> None:
    response = client.get("/api/v1/plants/plant-nonexistent")
    assert response.status_code == 404


def test_get_plant_risk() -> None:
    response = client.get("/api/v1/plants/plant-0000/risk")
    assert response.status_code == 200
    data = response.json()
    assert data["plant_id"] == "plant-0000"
    assert "risk_probability" in data
    assert 0.0 <= data["risk_probability"] <= 1.0
    assert "risk_class" in data
    assert data["risk_class"] in ("LOW", "MEDIUM", "HIGH", "CRITICAL")
    assert "prediction_interval_lower" in data
    assert "prediction_interval_upper" in data
    assert data["prediction_interval_lower"] <= data["risk_probability"] <= data["prediction_interval_upper"]
    assert "top_factors" in data
    assert "data_freshness_hours" in data
    assert "data_mode" in data


def test_get_top_risk() -> None:
    response = client.get("/api/v1/risk/top?n=5")
    assert response.status_code == 200
    data = response.json()
    assert "plants" in data
    assert len(data["plants"]) <= 5
    assert "total_scored" in data
    assert "data_mode" in data

    # Verify sorted descending by risk_probability
    probs = [p["risk_probability"] for p in data["plants"]]
    assert probs == sorted(probs, reverse=True)


def test_batch_prediction() -> None:
    payload = {"plant_ids": ["plant-0000", "plant-0001", "plant-0002"]}
    response = client.post("/api/v1/predictions/batch", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert "predictions" in data
    assert len(data["predictions"]) == 3
    assert "data_mode" in data


def test_prediction_history() -> None:
    response = client.get("/api/v1/predictions/plant-0000/history?days=30")
    assert response.status_code == 200
    data = response.json()
    assert data["plant_id"] == "plant-0000"
    assert "history" in data
    assert "data_mode" in data


def test_data_quality_report() -> None:
    response = client.get("/api/v1/data-quality")
    assert response.status_code == 200
    data = response.json()
    assert "data_mode" in data


def test_list_models() -> None:
    response = client.get("/api/v1/models")
    assert response.status_code == 200
    data = response.json()
    assert "models" in data
    assert "data_mode" in data


# ─────────────────────────────────────────────────────────────────
# Phase 2 Endpoints Tests
# ─────────────────────────────────────────────────────────────────


def test_graph_topology_endpoint() -> None:
    response = client.get("/api/v1/graph/topology")
    assert response.status_code == 200
    data = response.json()
    assert "nodes" in data
    assert "edges" in data
    assert len(data["nodes"]) >= 30
    assert "data_mode" in data


def test_graph_asset_and_dependencies() -> None:
    # First get topology to pick a valid node ID
    top_res = client.get("/api/v1/graph/topology")
    nodes = top_res.json()["nodes"]
    sample_id = nodes[0]["id"]

    # Asset detail
    asset_res = client.get(f"/api/v1/graph/assets/{sample_id}")
    assert asset_res.status_code == 200
    assert asset_res.json()["name"] == nodes[0]["name"]

    # Dependencies subgraph
    dep_res = client.get(f"/api/v1/graph/dependencies/{sample_id}?depth=2")
    assert dep_res.status_code == 200
    dep_data = dep_res.json()
    assert "nodes" in dep_data
    assert "edges" in dep_data


def test_scenario_creation_and_cascade_retrieval() -> None:
    # Get a mine ID from topology
    top_res = client.get("/api/v1/graph/topology")
    mine_node = next(n for n in top_res.json()["nodes"] if n.get("_node_type") == "coal_mine")

    payload = {
        "name": "Integration Test Scenario",
        "description": "Testing API scenario endpoint",
        "disruptions": [
            {
                "node_id": mine_node["id"],
                "disruption_type": "SUPPLY_REDUCTION",
                "magnitude": 0.8,
                "duration_days": 4.0,
            }
        ],
        "simulation_days": 10,
    }

    # POST /api/v1/scenarios
    post_res = client.post("/api/v1/scenarios", json=payload)
    assert post_res.status_code == 200
    scen_data = post_res.json()
    assert "scenario_id" in scen_data
    assert "summary_statistics" in scen_data
    assert "cascade_result" in scen_data
    assert len(scen_data["model_assumptions"]) > 0

    scen_id = scen_data["scenario_id"]

    # GET /api/v1/scenarios
    list_res = client.get("/api/v1/scenarios")
    assert list_res.status_code == 200
    assert any(s["id"] == scen_id for s in list_res.json()["scenarios"])

    # GET /api/v1/scenarios/{id}
    get_res = client.get(f"/api/v1/scenarios/{scen_id}")
    assert get_res.status_code == 200
    assert get_res.json()["definition"]["name"] == "Integration Test Scenario"

    # GET /api/v1/scenarios/{id}/impact
    impact_res = client.get(f"/api/v1/scenarios/{scen_id}/impact")
    assert impact_res.status_code == 200
    assert "summary" in impact_res.json()

    # GET /api/v1/cascades/{id}
    cascade_res = client.get(f"/api/v1/cascades/{scen_id}")
    assert cascade_res.status_code == 200
    assert "cascade_result" in cascade_res.json()


def test_power_simulation_endpoint() -> None:
    payload = {
        "generation_changes": {"plant-0000": 0.8},
        "demand_mw": 26500.0,
        "available_alternatives": ["plant-0004"],
    }
    response = client.post("/api/v1/simulation/power", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert "total_generation_available_mw" in data
    assert "total_demand_mw" in data
    assert "disclaimer" in data
    assert "Simplified model" in data["disclaimer"]
    assert len(data["model_assumptions"]) > 0

