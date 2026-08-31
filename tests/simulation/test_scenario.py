"""Tests for NEXUS Scenario Engine."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone

import pytest

from nexus.graph.cascade import DisruptionEvent, DisruptionType
from nexus.graph.fixtures import FIXTURE_MINES
from nexus.simulation.scenario import (
    ScenarioDefinition,
    ScenarioEngine,
    get_scenario_engine,
)


class TestScenarioEngine:
    """Test scenario execution and trajectory modeling."""

    def test_run_scenario_success(self) -> None:
        engine = ScenarioEngine()
        target_mine = FIXTURE_MINES[0]

        scenario = ScenarioDefinition(
            name="Singrauli Flood 4-Day Disruption",
            description="Simulated 4-day heavy rainfall causing supply shortfall at Singrauli",
            disruptions=[
                DisruptionEvent(
                    node_id=target_mine.id,
                    disruption_type=DisruptionType.SUPPLY_REDUCTION,
                    magnitude=0.75,
                    duration_days=4.0,
                    start_time=datetime.now(tz=timezone.utc),
                )
            ],
            simulation_days=10,
        )

        result = engine.run_scenario(scenario)

        assert result.scenario_id == scenario.id
        assert len(result.inventory_trajectories) > 0
        assert len(result.generation_impact_timeline) > 0
        assert result.summary_statistics.peak_mw_loss > 0.0
        assert len(result.model_assumptions) > 0

    def test_scenario_retrieval_by_id(self) -> None:
        engine = ScenarioEngine()
        target_mine = FIXTURE_MINES[0]
        scenario_id = uuid.uuid4()

        scenario = ScenarioDefinition(
            id=scenario_id,
            name="Test Retrieval Scenario",
            disruptions=[
                DisruptionEvent(
                    node_id=target_mine.id,
                    magnitude=0.5,
                    duration_days=2.0,
                    start_time=datetime.now(tz=timezone.utc),
                )
            ],
        )

        engine.run_scenario(scenario)
        retrieved = engine.get_scenario(scenario_id)

        assert retrieved is not None
        assert retrieved.scenario_id == scenario_id
        assert retrieved.definition.name == "Test Retrieval Scenario"

    def test_list_scenarios(self) -> None:
        engine = ScenarioEngine()
        target_mine = FIXTURE_MINES[0]

        scenario = ScenarioDefinition(
            name="Scenario 1",
            disruptions=[
                DisruptionEvent(
                    node_id=target_mine.id,
                    magnitude=0.5,
                    duration_days=2.0,
                    start_time=datetime.now(tz=timezone.utc),
                )
            ],
        )
        engine.run_scenario(scenario)
        scenarios_list = engine.list_scenarios()
        assert len(scenarios_list) >= 1
        assert "name" in scenarios_list[0]
        assert "peak_mw_loss" in scenarios_list[0]

    def test_global_singleton(self) -> None:
        eng1 = get_scenario_engine()
        eng2 = get_scenario_engine()
        assert eng1 is eng2
