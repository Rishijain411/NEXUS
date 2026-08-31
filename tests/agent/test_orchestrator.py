"""Unit and integration tests for Agent Orchestrator & Logical Agents (M18).

Verifies:
- AgentOrchestrator invokes logical agents and executes tool calls deterministically.
- All factual claims link to valid tool_call_id or chunk_id (INV-002).
- Nonexistent plant queries return refusal rather than fabricated data.
- Monitoring fleet scans return structured alert lists.
"""

from __future__ import annotations

import pytest

from nexus.agents.orchestrator import AgentOrchestrator, get_agent_orchestrator


class TestAgentOrchestrator:
    """Test suite for multi-agent investigation orchestration."""

    def test_investigate_valid_plant_flow(self) -> None:
        orchestrator = get_agent_orchestrator()
        run = orchestrator.investigate("plant-0000", "Why is outage risk elevated?")

        assert run.run_id.startswith("run_")
        assert run.plant_id == "plant-0000"
        assert len(run.tool_calls) >= 6
        assert len(run.retrieved_documents) >= 1

        report = run.final_report
        assert report.plant_id == "plant-0000"
        assert report.risk_level_after > 0.0
        assert len(report.feature_changes) >= 3
        assert len(report.claims) >= 4
        assert run.evidence_coverage_rate == 1.0
        assert run.unsupported_claim_rate == 0.0

        # Assert every claim has at least one evidence object
        for c in report.claims:
            assert len(c.evidence) > 0
            for ev in c.evidence:
                assert ev.type in ["tool_call", "document"]
                if ev.type == "tool_call":
                    assert ev.tool_call_id.startswith("tool_")
                elif ev.type == "document":
                    assert ev.chunk_id.startswith("chunk_")

    def test_investigate_nonexistent_plant_refusal(self) -> None:
        """Assert agent refuses to invent plant data when asset does not exist."""
        orchestrator = get_agent_orchestrator()
        run = orchestrator.investigate("plant-nonexistent-9999", "Explain why risk increased")

        assert "refused" in run.final_report.summary.lower() or "not found" in run.final_report.summary.lower()
        assert run.final_report.risk_level_after == 0.0

    def test_monitoring_all_fleet_scan(self) -> None:
        orchestrator = get_agent_orchestrator()
        res = orchestrator.monitor_all(threshold=0.20)

        assert "alerts_count" in res
        assert isinstance(res["alerts"], list)
