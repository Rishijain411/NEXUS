"""Unit and integration tests for Phase 3 Agent Investigation API endpoints."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from apps.api.main import app

client = TestClient(app)


class TestAgentAPIEndpoints:
    """Test suite for Agent Investigation API."""

    def test_agent_investigate_endpoint(self) -> None:
        response = client.post(
            "/api/v1/agent/investigate",
            json={"plant_id": "plant-0000", "question": "Why did outage risk probability increase?"},
        )
        assert response.status_code == 200
        data = response.json()
        assert "run_id" in data
        assert "final_report" in data
        assert len(data["tool_calls"]) > 0
        assert data["evidence_coverage_rate"] == 1.0

        run_id = data["run_id"]

        # Test GET run
        get_res = client.get(f"/api/v1/agent/runs/{run_id}")
        assert get_res.status_code == 200
        assert get_res.json()["run_id"] == run_id

        # Test GET tool calls
        tc_res = client.get(f"/api/v1/agent/runs/{run_id}/tool-calls")
        assert tc_res.status_code == 200
        assert len(tc_res.json()) > 0

        # Test GET evidence
        ev_res = client.get(f"/api/v1/agent/runs/{run_id}/evidence")
        assert ev_res.status_code == 200
        assert len(ev_res.json()) > 0

    def test_agent_explain_endpoint(self) -> None:
        response = client.post(
            "/api/v1/agent/explain",
            json={"plant_id": "plant-0000"},
        )
        assert response.status_code == 200
        data = response.json()
        assert "summary" in data
        assert "claims" in data
        assert data["plant_id"] == "plant-0000"

    def test_nonexistent_run_404(self) -> None:
        response = client.get("/api/v1/agent/runs/run_fake_nonexistent_123")
        assert response.status_code == 404
