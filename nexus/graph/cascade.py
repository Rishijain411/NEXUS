"""NEXUS Cascade Propagation Engine.

Deterministic propagation engine for infrastructure disruptions.
Math only — no LLM in the loop.

Propagates disruptions through the infrastructure dependency graph:
1. Supply / Route disruption -> Inventory decline at dependent plants
2. Inventory decline -> Generation reduction based on days to critical
3. Generation reduction -> Grid stress and load shedding risk at grid regions and load centers

Every step explicitly records modeling assumptions and supporting evidence.
"""

from __future__ import annotations

import argparse
import json
import sys
import uuid
from datetime import datetime, timedelta, timezone
from enum import Enum
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator

from nexus.graph.cascade_config import CascadeConfig
from nexus.graph.infrastructure import InfrastructureGraph
from nexus.graph.schema import NodeType, RelationshipType


# ─────────────────────────────────────────────────────────────────
# Enums and Domain Models
# ─────────────────────────────────────────────────────────────────


class DisruptionType(str, Enum):
    """Types of infrastructure disruptions."""

    SUPPLY_REDUCTION = "SUPPLY_REDUCTION"
    ROUTE_CLOSURE = "ROUTE_CLOSURE"
    MINE_OUTAGE = "MINE_OUTAGE"
    RAIL_BLOCKAGE = "RAIL_BLOCKAGE"
    WEATHER_IMPACT = "WEATHER_IMPACT"
    PLANT_TRIP = "PLANT_TRIP"
    GRID_FAULT = "GRID_FAULT"


class DisruptionEvent(BaseModel):
    """A discrete infrastructure disruption initiating a cascade."""

    model_config = ConfigDict(populate_by_name=True)

    node_id: uuid.UUID = Field(description="UUID of the initial disrupted asset")
    disruption_type: DisruptionType = Field(
        default=DisruptionType.SUPPLY_REDUCTION,
        description="Type of disruption event",
    )
    magnitude: float = Field(
        ge=0.0,
        le=1.0,
        description="Fraction of capacity lost (0.0 to 1.0)",
    )
    start_time: datetime = Field(
        default_factory=lambda: datetime.now(tz=timezone.utc),
        description="UTC start timestamp of disruption",
    )
    duration_days: float = Field(
        default=4.0,
        gt=0.0,
        description="Expected duration of disruption in days",
    )
    uncertainty: float = Field(
        default=0.1,
        ge=0.0,
        le=1.0,
        description="Uncertainty score (0 to 1)",
    )

    @field_validator("start_time")
    @classmethod
    def must_be_utc(cls, v: datetime) -> datetime:
        """INV-004: All timestamps must be UTC-aware."""
        if v.tzinfo is None:
            raise ValueError("start_time must be UTC-aware. INV-004 violation.")
        return v


class CascadeStep(BaseModel):
    """A single deterministic propagation step between two nodes."""

    from_node: uuid.UUID
    to_node: uuid.UUID
    relationship: str
    impact_fraction: float = Field(ge=0.0, le=1.0)
    timestamp: datetime
    assumptions: list[str] = Field(default_factory=list)
    evidence: list[str] = Field(default_factory=list)

    @field_validator("timestamp")
    @classmethod
    def must_be_utc(cls, v: datetime) -> datetime:
        if v.tzinfo is None:
            raise ValueError("timestamp must be UTC-aware. INV-004 violation.")
        return v


class AffectedNode(BaseModel):
    """An asset affected by cascade propagation."""

    node_id: uuid.UUID
    node_name: str
    asset_type: str
    impact_fraction: float = Field(ge=0.0, le=1.0)
    impact_type: str  # e.g., "supply_reduction", "inventory_decline", "generation_loss", "grid_stress"
    impact_value_mw: float = 0.0
    days_to_critical: float | None = None
    estimated_stock_days: float | None = None
    assumptions: list[str] = Field(default_factory=list)


class AffectedEdge(BaseModel):
    """A transport or supply edge affected by disruption."""

    source_id: uuid.UUID
    target_id: uuid.UUID
    relationship: str
    capacity_reduction_fraction: float
    remaining_capacity: float | None = None


class TimelinePoint(BaseModel):
    """Time-series point in the cascade impact trajectory."""

    timestamp: datetime
    hours_from_start: float
    total_generation_impact_mw: float
    affected_plant_count: int
    critical_plant_count: int
    grid_stress_pct: float


class CascadeResult(BaseModel):
    """Result of running deterministic cascade propagation."""

    model_config = ConfigDict(
        populate_by_name=True,
        protected_namespaces=(),
    )

    source: DisruptionEvent
    affected_nodes: list[AffectedNode] = Field(default_factory=list)
    affected_edges: list[AffectedEdge] = Field(default_factory=list)
    propagation_path: list[CascadeStep] = Field(default_factory=list)
    total_generation_impact_mw: float = 0.0
    timeline: list[TimelinePoint] = Field(default_factory=list)
    model_assumptions: list[str] = Field(default_factory=list)
    created_at: datetime = Field(
        default_factory=lambda: datetime.now(tz=timezone.utc)
    )

    @field_validator("created_at")
    @classmethod
    def must_be_utc(cls, v: datetime) -> datetime:
        if v.tzinfo is None:
            raise ValueError("created_at must be UTC-aware. INV-004 violation.")
        return v


# ─────────────────────────────────────────────────────────────────
# Cascade Engine Implementation
# ─────────────────────────────────────────────────────────────────


class CascadeEngine:
    """Deterministic Cascade Propagation Engine.

    Calculates cascade impacts across infrastructure assets using
    physical conservation laws, normative depletion curves, and
    configurable threshold rules.
    """

    def __init__(self, config: CascadeConfig | None = None) -> None:
        self.config = config or CascadeConfig()

    def propagate(
        self,
        source_disruption: DisruptionEvent,
        graph: InfrastructureGraph,
        max_depth: int | None = None,
    ) -> CascadeResult:
        """Run deterministic cascade propagation from a disruption source.

        Args:
            source_disruption: The initiating disruption event.
            graph: The infrastructure dependency graph.
            max_depth: Maximum propagation hops (defaults to config).

        Returns:
            CascadeResult with full path, affected assets, and hourly/daily timeline.
        """
        depth_limit = max_depth or self.config.max_propagation_depth
        source_str_id = str(source_disruption.node_id)
        source_node_data = graph.get_node(source_str_id)

        if not source_node_data:
            raise ValueError(f"Source disruption node '{source_str_id}' not found in graph.")

        propagation_steps: list[CascadeStep] = []
        affected_nodes_map: dict[str, AffectedNode] = {}
        affected_edges_map: dict[tuple[str, str], AffectedEdge] = {}
        assumptions_list: list[str] = [
            "Deterministic cascade propagation model (no stochastic generation variation).",
            "Inventory decline assumes linear depletion at normative plant burn rate.",
            f"Generation reduction tiers: <{self.config.generation_reduction_critical_days}d stock = -{int(self.config.generation_reduction_critical_fraction*100)}%, <{self.config.generation_reduction_high_days}d stock = -{int(self.config.generation_reduction_high_fraction*100)}%, <{self.config.generation_reduction_medium_days}d stock = -{int(self.config.generation_reduction_medium_fraction*100)}%.",
        ]

        # Add initial source node as affected
        source_name = source_node_data.get("name", source_str_id)
        source_type = source_node_data.get("_node_type", "unknown")
        affected_nodes_map[source_str_id] = AffectedNode(
            node_id=source_disruption.node_id,
            node_name=source_name,
            asset_type=source_type,
            impact_fraction=source_disruption.magnitude,
            impact_type="primary_disruption",
            assumptions=[f"Source disruption '{source_disruption.disruption_type.value}' with magnitude {source_disruption.magnitude:.1%}"],
        )

        # BFS Queue: (current_node_id, current_impact_fraction, current_depth, current_timestamp)
        queue: list[tuple[str, float, int, datetime]] = [
            (source_str_id, source_disruption.magnitude, 0, source_disruption.start_time)
        ]
        visited_depths: dict[str, int] = {source_str_id: 0}

        while queue:
            curr_id, curr_impact, curr_depth, curr_time = queue.pop(0)

            if curr_depth >= depth_limit:
                continue

            curr_node_data = graph.get_node(curr_id) or {}
            curr_name = curr_node_data.get("name", curr_id)

            # Traverse outgoing successors
            for succ_id in graph.graph.successors(curr_id):
                edge_data = graph.graph.edges[curr_id, succ_id]
                rel = edge_data.get("relationship", "RELATES_TO")
                succ_node_data = graph.get_node(succ_id) or {}
                succ_name = succ_node_data.get("name", succ_id)
                succ_type = succ_node_data.get("_node_type", "unknown")

                step_assumptions: list[str] = []
                step_evidence: list[str] = []
                impact_fraction = curr_impact

                # Edge capacity modification
                edge_key = (curr_id, succ_id)
                affected_edges_map[edge_key] = AffectedEdge(
                    source_id=uuid.UUID(curr_id),
                    target_id=uuid.UUID(succ_id),
                    relationship=rel,
                    capacity_reduction_fraction=impact_fraction,
                )

                # Propagation logic per relationship and target node type
                step_time = curr_time + timedelta(hours=6)

                if rel in (RelationshipType.TRANSPORTS_VIA.value, RelationshipType.SUPPLIES.value):
                    if succ_type == NodeType.POWER_PLANT.value:
                        # Rule 1: SUPPLY_REDUCTION -> INVENTORY_DECLINE
                        plant_cap_mw = float(succ_node_data.get("installed_capacity_mw") or succ_node_data.get("capacity") or 1000.0)
                        daily_consumption = float(succ_node_data.get("daily_consumption_tonnes") or self.config.default_daily_consumption_tonnes)
                        current_stock = float(succ_node_data.get("current_stock_days") or self.config.default_stock_days)
                        crit_thresh = float(succ_node_data.get("critical_stock_threshold_days") or self.config.default_critical_threshold)

                        # Fraction of supply lost from this specific route
                        alt_count = graph.compute_alternative_routes(succ_id)
                        if alt_count > 0:
                            mitigation = min(0.4, 0.2 * alt_count)
                            effective_supply_loss = impact_fraction * (1.0 - mitigation)
                            step_assumptions.append(f"Plant '{succ_name}' has {alt_count} alternative route(s); mitigated supply loss by {mitigation:.0%}.")
                        else:
                            effective_supply_loss = impact_fraction
                            step_assumptions.append(f"Assumes 100% of disrupted coal for Plant '{succ_name}' arrives via single supply link without immediate rerouting.")

                        # Calculate inventory decline over disruption duration
                        # inventory_decline_per_day = normal_consumption - reduced_delivery
                        # days_to_critical = (current_stock - critical_threshold) / (inventory_decline_per_day / normal_consumption)
                        fraction_loss_per_day = effective_supply_loss
                        if fraction_loss_per_day > 0:
                            stock_depletion_rate_days_per_day = fraction_loss_per_day
                            days_to_critical = max(0.0, (current_stock - crit_thresh) / stock_depletion_rate_days_per_day)
                        else:
                            days_to_critical = 999.0

                        # Rule 2: INVENTORY_DECLINE -> GENERATION_REDUCTION
                        if days_to_critical < self.config.generation_reduction_critical_days:
                            gen_reduction_frac = self.config.generation_reduction_critical_fraction
                            step_assumptions.append(f"Days to critical stock ({days_to_critical:.1f}d) < {self.config.generation_reduction_critical_days}d -> severe generation curtailment ({gen_reduction_frac:.0%}).")
                        elif days_to_critical < self.config.generation_reduction_high_days:
                            gen_reduction_frac = self.config.generation_reduction_high_fraction
                            step_assumptions.append(f"Days to critical stock ({days_to_critical:.1f}d) < {self.config.generation_reduction_high_days}d -> moderate generation curtailment ({gen_reduction_frac:.0%}).")
                        elif days_to_critical < self.config.generation_reduction_medium_days:
                            gen_reduction_frac = self.config.generation_reduction_medium_fraction
                            step_assumptions.append(f"Days to critical stock ({days_to_critical:.1f}d) < {self.config.generation_reduction_medium_days}d -> minor generation curtailment ({gen_reduction_frac:.0%}).")
                        else:
                            gen_reduction_frac = min(0.1, 0.05 * effective_supply_loss)
                            step_assumptions.append(f"Stock buffer sufficient ({days_to_critical:.1f}d); precautionary curtailment ({gen_reduction_frac:.0%}).")

                        generation_loss_mw = plant_cap_mw * gen_reduction_frac

                        affected_nodes_map[succ_id] = AffectedNode(
                            node_id=uuid.UUID(succ_id),
                            node_name=succ_name,
                            asset_type=succ_type,
                            impact_fraction=gen_reduction_frac,
                            impact_type="generation_reduction",
                            impact_value_mw=generation_loss_mw,
                            days_to_critical=round(days_to_critical, 1),
                            estimated_stock_days=round(max(0.0, current_stock - (fraction_loss_per_day * source_disruption.duration_days)), 1),
                            assumptions=step_assumptions,
                        )
                        impact_fraction = gen_reduction_frac
                    else:
                        # Intermediate hub
                        step_assumptions.append(f"Transport throughput reduced at hub '{succ_name}' by {impact_fraction:.1%}.")
                        affected_nodes_map[succ_id] = AffectedNode(
                            node_id=uuid.UUID(succ_id),
                            node_name=succ_name,
                            asset_type=succ_type,
                            impact_fraction=impact_fraction,
                            impact_type="throughput_reduction",
                            assumptions=step_assumptions,
                        )

                elif rel == RelationshipType.DEPENDS_ON.value:
                    # Rule 3: GENERATION_REDUCTION -> GRID_STRESS
                    if succ_type == NodeType.GRID_REGION.value:
                        region_peak_mw = float(succ_node_data.get("peak_demand_mw") or 50000.0)
                        gen_loss_mw = affected_nodes_map.get(curr_id, AffectedNode(node_id=uuid.UUID(curr_id), node_name=curr_name, asset_type="plant", impact_fraction=0.0, impact_type="none")).impact_value_mw
                        grid_stress_fraction = min(1.0, gen_loss_mw / region_peak_mw)

                        step_assumptions.append(
                            f"Grid region '{succ_name}' absorbs {gen_loss_mw:.1f} MW generation loss against peak demand {region_peak_mw:.0f} MW (stress: {grid_stress_fraction:.2%})."
                        )
                        affected_nodes_map[succ_id] = AffectedNode(
                            node_id=uuid.UUID(succ_id),
                            node_name=succ_name,
                            asset_type=succ_type,
                            impact_fraction=grid_stress_fraction,
                            impact_type="grid_stress",
                            impact_value_mw=gen_loss_mw,
                            assumptions=step_assumptions,
                        )
                        impact_fraction = grid_stress_fraction

                elif rel == RelationshipType.CONNECTS_TO.value:
                    # Grid -> Load Center
                    if succ_type == NodeType.LOAD_CENTER.value:
                        lc_peak_mw = float(succ_node_data.get("peak_demand_mw") or 5000.0)
                        load_risk_mw = min(lc_peak_mw, curr_impact * lc_peak_mw)
                        step_assumptions.append(
                            f"Load center '{succ_name}' exposed to potential load shedding of {load_risk_mw:.1f} MW under regional grid stress."
                        )
                        affected_nodes_map[succ_id] = AffectedNode(
                            node_id=uuid.UUID(succ_id),
                            node_name=succ_name,
                            asset_type=succ_type,
                            impact_fraction=curr_impact,
                            impact_type="load_shedding_risk",
                            impact_value_mw=load_risk_mw,
                            assumptions=step_assumptions,
                        )

                step_evidence.append(f"Graph relationship {curr_name} --[{rel}]--> {succ_name}")
                propagation_steps.append(
                    CascadeStep(
                        from_node=uuid.UUID(curr_id),
                        to_node=uuid.UUID(succ_id),
                        relationship=rel,
                        impact_fraction=round(impact_fraction, 4),
                        timestamp=step_time,
                        assumptions=step_assumptions,
                        evidence=step_evidence,
                    )
                )

                if succ_id not in visited_depths or visited_depths[succ_id] > curr_depth + 1:
                    visited_depths[succ_id] = curr_depth + 1
                    queue.append((succ_id, impact_fraction, curr_depth + 1, step_time))

        # Compute total generation impact
        total_gen_impact_mw = sum(
            node.impact_value_mw
            for node in affected_nodes_map.values()
            if node.impact_type == "generation_reduction"
        )

        # Generate timeline (hourly for 72h, daily thereafter up to 14 days)
        timeline = self._generate_timeline(
            source_disruption=source_disruption,
            affected_nodes=list(affected_nodes_map.values()),
            total_gen_mw=total_gen_impact_mw,
        )

        return CascadeResult(
            source=source_disruption,
            affected_nodes=list(affected_nodes_map.values()),
            affected_edges=list(affected_edges_map.values()),
            propagation_path=propagation_steps,
            total_generation_impact_mw=round(total_gen_impact_mw, 2),
            timeline=timeline,
            model_assumptions=assumptions_list,
            created_at=datetime.now(tz=timezone.utc),
        )

    def _generate_timeline(
        self,
        source_disruption: DisruptionEvent,
        affected_nodes: list[AffectedNode],
        total_gen_mw: float,
    ) -> list[TimelinePoint]:
        """Generate an hourly (0-72h) and daily (4-14d) timeline of cascade progression."""
        timeline: list[TimelinePoint] = []
        start = source_disruption.start_time
        total_hours = min(336, int(max(source_disruption.duration_days * 24, 72)))

        plant_nodes = [n for n in affected_nodes if n.impact_type == "generation_reduction"]
        total_plants = len(plant_nodes)

        # Hourly points for first 72h
        for h in range(0, min(73, total_hours + 1), 6):
            time_pt = start + timedelta(hours=h)
            # Ramp-up curve over first 48 hours
            progress = min(1.0, h / 48.0) if h > 0 else 0.0
            gen_mw = total_gen_mw * progress
            crit_count = sum(1 for p in plant_nodes if p.days_to_critical is not None and p.days_to_critical <= (h / 24.0))

            timeline.append(
                TimelinePoint(
                    timestamp=time_pt,
                    hours_from_start=float(h),
                    total_generation_impact_mw=round(gen_mw, 2),
                    affected_plant_count=total_plants if h >= 12 else max(1, int(total_plants * progress)),
                    critical_plant_count=crit_count,
                    grid_stress_pct=round(min(100.0, (gen_mw / 45000.0) * 100), 2),
                )
            )

        # Daily points beyond 72h
        if total_hours > 72:
            for day in range(4, int(source_disruption.duration_days) + 3):
                h = day * 24
                time_pt = start + timedelta(days=day)
                # If disruption ends, start recovery
                if day > source_disruption.duration_days:
                    recovery_factor = max(0.0, 1.0 - (day - source_disruption.duration_days) * 0.4)
                else:
                    recovery_factor = 1.0

                gen_mw = total_gen_mw * recovery_factor
                crit_count = sum(1 for p in plant_nodes if p.days_to_critical is not None and p.days_to_critical <= day)

                timeline.append(
                    TimelinePoint(
                        timestamp=time_pt,
                        hours_from_start=float(h),
                        total_generation_impact_mw=round(gen_mw, 2),
                        affected_plant_count=int(total_plants * recovery_factor),
                        critical_plant_count=int(crit_count * recovery_factor),
                        grid_stress_pct=round(min(100.0, (gen_mw / 45000.0) * 100), 2),
                    )
                )

        return timeline


# ─────────────────────────────────────────────────────────────────
# CLI Entry Point
# ─────────────────────────────────────────────────────────────────


def main() -> None:
    """CLI entry point for cascade demo scenario."""
    parser = argparse.ArgumentParser(description="NEXUS Cascade Propagation Engine")
    parser.add_argument(
        "--demo-scenario",
        action="store_true",
        help="Run demo disruption scenario on Singrauli coalfield",
    )
    parser.add_argument(
        "--duration",
        type=float,
        default=4.0,
        help="Duration of disruption in days (default: 4.0)",
    )
    parser.add_argument(
        "--magnitude",
        type=float,
        default=0.8,
        help="Magnitude fraction lost (default: 0.8)",
    )
    args = parser.parse_args()

    from nexus.graph.fixtures import FIXTURE_MINES, build_fixture_graph

    print("=" * 60)
    print("NEXUS Cascade Propagation Engine -- Demo Scenario")
    print("=" * 60)
    print()

    graph = build_fixture_graph()
    target_mine = FIXTURE_MINES[0]  # Singrauli

    print(f"Initiating disruption at: {target_mine.name} ({target_mine.id})")
    print(f"Disruption Type: SUPPLY_REDUCTION")
    print(f"Magnitude:       {args.magnitude:.0%}")
    print(f"Duration:        {args.duration} days")
    print()

    disruption = DisruptionEvent(
        node_id=target_mine.id,
        disruption_type=DisruptionType.SUPPLY_REDUCTION,
        magnitude=args.magnitude,
        duration_days=args.duration,
        start_time=datetime.now(tz=timezone.utc),
    )

    engine = CascadeEngine()
    result = engine.propagate(disruption, graph)

    print("=== Cascade Results ===")
    print(f"Total Affected Nodes:          {len(result.affected_nodes)}")
    print(f"Total Affected Edges:          {len(result.affected_edges)}")
    print(f"Propagation Steps:             {len(result.propagation_path)}")
    print(f"Total Generation Impact:       {result.total_generation_impact_mw:,.1f} MW")
    print(f"Timeline Points:               {len(result.timeline)}")
    print()

    print("=== Affected Infrastructure Assets ===")
    for node in result.affected_nodes:
        impact_val_str = f" ({node.impact_value_mw:,.0f} MW)" if node.impact_value_mw > 0 else ""
        stock_str = f" [Days to crit: {node.days_to_critical}d]" if node.days_to_critical is not None else ""
        print(f"  - [{node.asset_type.upper()}] {node.node_name}: {node.impact_type} (-{node.impact_fraction:.0%}){impact_val_str}{stock_str}")

    print()
    print("=== Modeling Assumptions Recorded ===")
    for asm in result.model_assumptions:
        print(f"  * {asm}")

    print()
    print("=== Sample Step Assumptions ===")
    for step in result.propagation_path[:4]:
        print(f"  Step {step.relationship} -> {step.to_node}:")
        for asm in step.assumptions:
            print(f"    - {asm}")

    print()
    print("[PASS] Cascade scenario simulation complete.")
    sys.exit(0)


if __name__ == "__main__":
    main()
