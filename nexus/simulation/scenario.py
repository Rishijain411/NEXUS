"""NEXUS Scenario Engine.

Simulates multi-day cascading disruptions across the infrastructure dependency
graph, generating inventory depletion curves, generation impact trajectories,
and risk progression per asset.
"""

from __future__ import annotations

import logging
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator

from nexus.graph.cascade import CascadeEngine, CascadeResult, DisruptionEvent, DisruptionType
from nexus.graph.fixtures import build_fixture_graph
from nexus.graph.infrastructure import InfrastructureGraph

logger = logging.getLogger(__name__)


# ─────────────────────────────────────────────────────────────────
# Scenario Domain Models
# ─────────────────────────────────────────────────────────────────


class InventoryPoint(BaseModel):
    """Daily coal stock level in an inventory trajectory."""

    date: str
    coal_stock_days: float
    coal_stock_tonnes: float
    is_critical: bool


class GenerationPoint(BaseModel):
    """Hourly or daily generation impact point."""

    timestamp: datetime
    actual_mw: float
    baseline_mw: float
    reduction_mw: float
    reduction_pct: float

    @field_validator("timestamp")
    @classmethod
    def must_be_utc(cls, v: datetime) -> datetime:
        if v.tzinfo is None:
            raise ValueError("timestamp must be UTC-aware. INV-004 violation.")
        return v


class RiskPoint(BaseModel):
    """Daily risk level for a plant under the scenario."""

    date: str
    risk_probability: float
    risk_class: str


class ScenarioSummary(BaseModel):
    """Aggregate statistics for a scenario."""

    total_generation_loss_mwh: float
    peak_mw_loss: float
    affected_plants_count: int
    critical_plants_count: int
    max_grid_stress_pct: float
    estimated_economic_impact_cr: float


class ScenarioDefinition(BaseModel):
    """Definition of a scenario to be simulated."""

    model_config = ConfigDict(populate_by_name=True)

    id: uuid.UUID = Field(default_factory=uuid.uuid4)
    name: str = Field(min_length=1, description="Human-readable scenario title")
    description: str = Field(default="", description="Detailed scenario narrative")
    disruptions: list[DisruptionEvent] = Field(
        min_length=1,
        description="One or more disruptions defining the scenario",
    )
    simulation_days: int = Field(
        default=14,
        ge=1,
        le=60,
        description="Horizon in days to simulate",
    )
    comparison_baseline: bool = Field(
        default=True,
        description="Whether to include no-disruption baseline comparison",
    )


class ScenarioResult(BaseModel):
    """Complete result of a scenario run."""

    model_config = ConfigDict(
        populate_by_name=True,
        protected_namespaces=(),
    )

    scenario_id: uuid.UUID
    definition: ScenarioDefinition
    cascade_result: CascadeResult
    inventory_trajectories: dict[str, list[InventoryPoint]] = Field(default_factory=dict)
    generation_impact_timeline: list[GenerationPoint] = Field(default_factory=list)
    risk_trajectory: dict[str, list[RiskPoint]] = Field(default_factory=dict)
    summary_statistics: ScenarioSummary
    model_assumptions: list[str] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=lambda: datetime.now(tz=timezone.utc))

    @field_validator("created_at")
    @classmethod
    def must_be_utc(cls, v: datetime) -> datetime:
        if v.tzinfo is None:
            raise ValueError("created_at must be UTC-aware. INV-004 violation.")
        return v


# ─────────────────────────────────────────────────────────────────
# Scenario Engine Implementation
# ─────────────────────────────────────────────────────────────────


class ScenarioEngine:
    """Orchestrates multi-disruption scenarios and persists results in memory."""

    def __init__(
        self,
        graph: InfrastructureGraph | None = None,
        cascade_engine: CascadeEngine | None = None,
    ) -> None:
        self.graph = graph or build_fixture_graph()
        self.cascade_engine = cascade_engine or CascadeEngine()
        self._results_store: dict[uuid.UUID, ScenarioResult] = {}

    def run_scenario(self, scenario: ScenarioDefinition) -> ScenarioResult:
        """Run a full multi-day simulation for a scenario definition.

        Args:
            scenario: The ScenarioDefinition configuration.

        Returns:
            ScenarioResult with trajectories, timelines, and assumptions.
        """
        # Run cascade propagation for primary disruption (or aggregated)
        primary_disruption = scenario.disruptions[0]
        cascade_result = self.cascade_engine.propagate(
            source_disruption=primary_disruption,
            graph=self.graph,
        )

        start_time = primary_disruption.start_time
        sim_days = scenario.simulation_days

        # 1. Build per-plant inventory trajectories
        inventory_trajectories: dict[str, list[InventoryPoint]] = {}
        risk_trajectory: dict[str, list[RiskPoint]] = {}

        affected_plants = [n for n in cascade_result.affected_nodes if n.impact_type == "generation_reduction"]

        for plant_aff in affected_plants:
            plant_id_str = str(plant_aff.node_id)
            node_data = self.graph.get_node(plant_id_str) or {}

            initial_stock_days = float(node_data.get("current_stock_days") or 20.0)
            daily_cons = float(node_data.get("daily_consumption_tonnes") or 20000.0)
            crit_thresh = float(node_data.get("critical_stock_threshold_days") or 7.0)

            # Daily depletion rate under disruption
            depletion_rate = plant_aff.impact_fraction

            inv_points: list[InventoryPoint] = []
            risk_points: list[RiskPoint] = []

            curr_stock_days = initial_stock_days

            for day_idx in range(sim_days):
                curr_date = (start_time + timedelta(days=day_idx)).strftime("%Y-%m-%d")

                # If within disruption duration, deplete faster
                if day_idx < primary_disruption.duration_days:
                    curr_stock_days = max(0.0, curr_stock_days - depletion_rate)
                else:
                    # Recovery: stock begins rebuilding slowly (+0.3 days/day)
                    curr_stock_days = min(30.0, curr_stock_days + 0.3)

                is_crit = curr_stock_days <= crit_thresh
                stock_tonnes = curr_stock_days * daily_cons

                inv_points.append(
                    InventoryPoint(
                        date=curr_date,
                        coal_stock_days=round(curr_stock_days, 1),
                        coal_stock_tonnes=round(stock_tonnes, 1),
                        is_critical=is_crit,
                    )
                )

                # Estimate risk probability from stock days
                if curr_stock_days <= 3.0:
                    prob = 0.92
                    r_class = "CRITICAL"
                elif curr_stock_days <= 7.0:
                    prob = 0.75
                    r_class = "HIGH"
                elif curr_stock_days <= 14.0:
                    prob = 0.45
                    r_class = "MEDIUM"
                else:
                    prob = 0.15
                    r_class = "LOW"

                risk_points.append(
                    RiskPoint(
                        date=curr_date,
                        risk_probability=prob,
                        risk_class=r_class,
                    )
                )

            inventory_trajectories[plant_id_str] = inv_points
            risk_trajectory[plant_id_str] = risk_points

        # 2. Build Generation Timeline
        generation_timeline: list[GenerationPoint] = []
        baseline_total_mw = sum(
            float((self.graph.get_node(str(p.node_id)) or {}).get("installed_capacity_mw") or 1000.0)
            for p in affected_plants
        )
        if baseline_total_mw == 0:
            baseline_total_mw = 5000.0

        for pt in cascade_result.timeline:
            reduction_mw = pt.total_generation_impact_mw
            actual_mw = max(0.0, baseline_total_mw - reduction_mw)
            pct = round((reduction_mw / baseline_total_mw) * 100, 2) if baseline_total_mw > 0 else 0.0

            generation_timeline.append(
                GenerationPoint(
                    timestamp=pt.timestamp,
                    actual_mw=round(actual_mw, 1),
                    baseline_mw=round(baseline_total_mw, 1),
                    reduction_mw=round(reduction_mw, 1),
                    reduction_pct=pct,
                )
            )

        # 3. Calculate Summary Statistics
        peak_mw = max((p.reduction_mw for p in generation_timeline), default=0.0)
        # Approximate MWh by integrating reduction over duration
        total_mwh = sum(p.reduction_mw * 6.0 for p in generation_timeline[:13])  # 72 hours hourly
        if len(generation_timeline) > 13:
            total_mwh += sum(p.reduction_mw * 24.0 for p in generation_timeline[13:])

        crit_count = sum(
            1 for p in affected_plants
            if p.days_to_critical is not None and p.days_to_critical <= primary_disruption.duration_days
        )
        max_stress = max((pt.grid_stress_pct for pt in cascade_result.timeline), default=0.0)
        # Economic impact rough estimate: Rs 8 / kWh = Rs 8,000 / MWh -> Crores = (MWh * 8000) / 1e7
        economic_cr = round((total_mwh * 8000.0) / 10_000_000.0, 2)

        summary = ScenarioSummary(
            total_generation_loss_mwh=round(total_mwh, 1),
            peak_mw_loss=round(peak_mw, 1),
            affected_plants_count=len(affected_plants),
            critical_plants_count=crit_count,
            max_grid_stress_pct=round(max_stress, 2),
            estimated_economic_impact_cr=economic_cr,
        )

        all_assumptions = list(cascade_result.model_assumptions)
        all_assumptions.append(f"Simulation horizon: {sim_days} days.")
        all_assumptions.append("Economic impact calculated at normative unserved energy cost rate of Rs 8/kWh.")

        result = ScenarioResult(
            scenario_id=scenario.id,
            definition=scenario,
            cascade_result=cascade_result,
            inventory_trajectories=inventory_trajectories,
            generation_impact_timeline=generation_timeline,
            risk_trajectory=risk_trajectory,
            summary_statistics=summary,
            model_assumptions=all_assumptions,
            created_at=datetime.now(tz=timezone.utc),
        )

        self._results_store[scenario.id] = result
        return result

    def get_scenario(self, scenario_id: uuid.UUID) -> ScenarioResult | None:
        """Retrieve a stored scenario result by ID."""
        return self._results_store.get(scenario_id)

    def list_scenarios(self) -> list[dict[str, Any]]:
        """List all available scenario results summary."""
        return [
            {
                "id": str(s.scenario_id),
                "name": s.definition.name,
                "created_at": s.created_at.isoformat(),
                "peak_mw_loss": s.summary_statistics.peak_mw_loss,
                "affected_plants_count": s.summary_statistics.affected_plants_count,
                "economic_impact_cr": s.summary_statistics.estimated_economic_impact_cr,
            }
            for s in self._results_store.values()
        ]


# Singleton instance for API usage
_global_scenario_engine: ScenarioEngine | None = None


def get_scenario_engine() -> ScenarioEngine:
    """Get or create the global ScenarioEngine singleton."""
    global _global_scenario_engine
    if _global_scenario_engine is None:
        _global_scenario_engine = ScenarioEngine()
    return _global_scenario_engine
