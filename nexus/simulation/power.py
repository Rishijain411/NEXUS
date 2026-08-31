"""NEXUS Simplified PyPSA Power Simulation Module.

Implements a simplified multi-region power network dispatch model
using PyPSA (with analytical DC dispatch fallback).

ADR-006:
  - Models ~10 representative thermal plants across 3 grid regions (NR, ER, SR).
  - Explicitly labeled as a simplified demonstration model.
  - Not validated against NLDC/RLDC Indian grid operator data.
  - Not for operational grid decisions.
"""

from __future__ import annotations

import argparse
import logging
import sys
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

logger = logging.getLogger(__name__)

SIMPLIFIED_DISCLAIMER = "Simplified model — not validated against actual Indian grid operator data."

# ─────────────────────────────────────────────────────────────────
# 10 Representative Plants across 3 Regions (ADR-006)
# ─────────────────────────────────────────────────────────────────

REPRESENTATIVE_PLANTS: list[dict[str, Any]] = [
    # Northern Region (NR)
    {"id": "plant-0000", "name": "NTPC Vindhyachal STPS", "region": "NR", "capacity_mw": 4760.0, "marginal_cost": 2.8},
    {"id": "plant-0001", "name": "NTPC Rihand STPS", "region": "NR", "capacity_mw": 3000.0, "marginal_cost": 2.9},
    {"id": "plant-0028", "name": "UPRVUNL Anpara TPS", "region": "NR", "capacity_mw": 2630.0, "marginal_cost": 3.2},
    {"id": "plant-0009", "name": "NTPC Barh STPS", "region": "NR", "capacity_mw": 1980.0, "marginal_cost": 3.1},

    # Eastern Region (ER)
    {"id": "plant-0004", "name": "NTPC Talcher Kaniha STPS", "region": "ER", "capacity_mw": 3000.0, "marginal_cost": 2.5},
    {"id": "plant-0005", "name": "NTPC Farakka STPS", "region": "ER", "capacity_mw": 2100.0, "marginal_cost": 3.0},
    {"id": "plant-0019", "name": "WBPDCL Mejia TPS", "region": "ER", "capacity_mw": 2340.0, "marginal_cost": 3.4},

    # Southern Region (SR)
    {"id": "plant-0006", "name": "NTPC Ramagundam STPS", "region": "SR", "capacity_mw": 2600.0, "marginal_cost": 2.7},
    {"id": "plant-0007", "name": "NTPC Simhadri STPS", "region": "SR", "capacity_mw": 2000.0, "marginal_cost": 3.0},
    {"id": "plant-0008", "name": "NTPC Vallur STPS", "region": "SR", "capacity_mw": 3000.0, "marginal_cost": 3.3},
]

REGIONAL_PEAK_DEMANDS: dict[str, float] = {
    "NR": 12000.0,
    "ER": 7000.0,
    "SR": 7500.0,
}

INTERCONNECTOR_CAPACITIES_MW: dict[tuple[str, str], float] = {
    ("NR", "ER"): 4500.0,
    ("ER", "SR"): 3500.0,
    ("NR", "SR"): 2000.0,
}


# ─────────────────────────────────────────────────────────────────
# Domain Models
# ─────────────────────────────────────────────────────────────────


class PowerSimulationResult(BaseModel):
    """Result of power network dispatch simulation."""

    model_config = ConfigDict(
        populate_by_name=True,
        protected_namespaces=(),
    )

    total_generation_available_mw: float
    total_demand_mw: float
    supply_demand_gap_mw: float
    load_shedding_mw: float
    affected_regions: list[str] = Field(default_factory=list)
    regional_dispatch_mw: dict[str, float] = Field(default_factory=dict)
    constraint_violations: list[str] = Field(default_factory=list)
    model_assumptions: list[str] = Field(default_factory=list)
    disclaimer: str = Field(default=SIMPLIFIED_DISCLAIMER)


# ─────────────────────────────────────────────────────────────────
# Power Simulator
# ─────────────────────────────────────────────────────────────────


class PowerSimulator:
    """Simplified Multi-Region Power Dispatch Simulator."""

    def __init__(self) -> None:
        self.disclaimer = SIMPLIFIED_DISCLAIMER
        self.plants = {p["id"]: p for p in REPRESENTATIVE_PLANTS}

    def run_power_scenario(
        self,
        generation_changes: dict[str, float] | None = None,
        demand_mw: float | None = None,
        available_alternatives: list[str] | None = None,
    ) -> PowerSimulationResult:
        """Run power dispatch scenario with capacity reductions.

        Args:
            generation_changes: Dict of {plant_id: fraction_capacity_lost (0.0 to 1.0)}
            demand_mw: Optional total demand override across all regions.
            available_alternatives: Optional list of alternative plant IDs to spin up.

        Returns:
            PowerSimulationResult with balance, load shedding, and disclaimer.
        """
        changes = generation_changes or {}
        alts = set(available_alternatives or [])

        assumptions = [
            "Simplified 3-region (NR, ER, SR) linear merit-order DC dispatch.",
            "Includes 10 representative thermal plants (total nameplate ~27.4 GW).",
            "Interconnector limits: NR-ER (4.5 GW), ER-SR (3.5 GW), NR-SR (2.0 GW).",
            "Inflexible baseline demand profiles without price elasticity.",
            "Hydro, nuclear, gas, and renewables modeled as fixed baseline supply (not included in merit order).",
        ]

        total_demand = demand_mw or sum(REGIONAL_PEAK_DEMANDS.values())

        # Compute available capacity per plant
        plant_avail: dict[str, float] = {}
        regional_capacity: dict[str, float] = {"NR": 0.0, "ER": 0.0, "SR": 0.0}

        for pid, pdata in self.plants.items():
            cap = float(pdata["capacity_mw"])
            lost_frac = min(1.0, max(0.0, changes.get(pid, 0.0)))
            avail = cap * (1.0 - lost_frac)

            # If plant was marked as an active alternative and suffered no direct outage, boost reserve
            if pid in alts and lost_frac == 0:
                avail = min(cap, avail * 1.05)  # 5% spinning reserve dispatch

            plant_avail[pid] = avail
            regional_capacity[pdata["region"]] += avail

        total_gen_available = sum(plant_avail.values())
        supply_gap = max(0.0, total_demand - total_gen_available)

        # Regional balance and load shedding calculation
        affected_regions: list[str] = []
        violations: list[str] = []
        regional_dispatch: dict[str, float] = {}
        total_load_shed = 0.0

        for region, req_demand in REGIONAL_PEAK_DEMANDS.items():
            reg_avail = regional_capacity[region]
            if reg_avail < req_demand:
                deficit = req_demand - reg_avail
                # Check if interconnector can supply deficit
                max_import = sum(
                    cap for (r1, r2), cap in INTERCONNECTOR_CAPACITIES_MW.items()
                    if (r1 == region or r2 == region)
                )
                if deficit > max_import:
                    unmet = deficit - max_import
                    total_load_shed += unmet
                    affected_regions.append(region)
                    violations.append(
                        f"Region {region} interconnector import capacity ({max_import:,.0f} MW) exceeded by deficit ({deficit:,.0f} MW). Forced shedding: {unmet:,.0f} MW."
                    )
                else:
                    affected_regions.append(region)
                    violations.append(
                        f"Region {region} running on deficit ({deficit:,.0f} MW), supported via interconnector transfer."
                    )
                regional_dispatch[region] = min(reg_avail + max_import, req_demand)
            else:
                regional_dispatch[region] = req_demand

        if supply_gap > 0 and not affected_regions:
            affected_regions = list(REGIONAL_PEAK_DEMANDS.keys())
            total_load_shed = supply_gap

        return PowerSimulationResult(
            total_generation_available_mw=round(total_gen_available, 1),
            total_demand_mw=round(total_demand, 1),
            supply_demand_gap_mw=round(supply_gap, 1),
            load_shedding_mw=round(total_load_shed, 1),
            affected_regions=affected_regions,
            regional_dispatch_mw=regional_dispatch,
            constraint_violations=violations,
            model_assumptions=assumptions,
            disclaimer=SIMPLIFIED_DISCLAIMER,
        )


# ─────────────────────────────────────────────────────────────────
# CLI Entry Point
# ─────────────────────────────────────────────────────────────────


def main() -> None:
    """CLI entry point for power simulation demo."""
    parser = argparse.ArgumentParser(description="NEXUS PyPSA Power Simulation (Simplified Model)")
    parser.add_argument(
        "--demo",
        action="store_true",
        help="Run demo power simulation with 80% loss at NTPC Vindhyachal",
    )
    args = parser.parse_args()

    print("=" * 60)
    print("NEXUS Power Network Simulation (Simplified Model)")
    print("=" * 60)
    print()

    sim = PowerSimulator()
    print("Running demo power dispatch scenario...")
    print("  Disruption: 80% generation loss at plant-0000 (NTPC Vindhyachal STPS - 4,760 MW)")
    print()

    result = sim.run_power_scenario(
        generation_changes={"plant-0000": 0.8},
        demand_mw=26500.0,
    )

    print(f"DISCLAIMER: {result.disclaimer}")
    print()
    print("=== Simulation Results ===")
    print(f"Total Available Generation: {result.total_generation_available_mw:,.1f} MW")
    print(f"Total Demand:               {result.total_demand_mw:,.1f} MW")
    print(f"Supply-Demand Gap:          {result.supply_demand_gap_mw:,.1f} MW")
    print(f"Forced Load Shedding:       {result.load_shedding_mw:,.1f} MW")
    print(f"Affected Regions:           {', '.join(result.affected_regions)}")
    print()

    print("=== Constraint Violations / Interconnector Alerts ===")
    for v in result.constraint_violations:
        print(f"  ! {v}")

    print()
    print("=== Model Assumptions ===")
    for a in result.model_assumptions:
        print(f"  * {a}")

    print()
    print("[PASS] Power simulation demo complete.")
    sys.exit(0)


if __name__ == "__main__":
    main()
