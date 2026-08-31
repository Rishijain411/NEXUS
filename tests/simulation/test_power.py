"""Tests for Simplified PyPSA Power Simulation Module."""

from __future__ import annotations

import pytest

from nexus.simulation.power import (
    PowerSimulator,
    SIMPLIFIED_DISCLAIMER,
)


class TestPowerSimulator:
    """Tests for PowerSimulator logic, disclaimer presence, and assumptions."""

    def test_power_simulation_disclaimer_always_present(self) -> None:
        """Gate 4 requirement: PyPSA output contains the disclaimer string."""
        sim = PowerSimulator()
        result = sim.run_power_scenario()

        assert result.disclaimer == SIMPLIFIED_DISCLAIMER
        assert "Simplified model" in result.disclaimer
        assert "not validated against actual Indian grid operator data" in result.disclaimer

    def test_power_simulation_assumptions_populated(self) -> None:
        sim = PowerSimulator()
        result = sim.run_power_scenario(generation_changes={"plant-0000": 0.5})

        assert len(result.model_assumptions) >= 3
        assert any("merit-order" in a.lower() or "3-region" in a.lower() for a in result.model_assumptions)

    def test_generation_loss_causes_deficit_or_shedding(self) -> None:
        sim = PowerSimulator()
        # Full loss of plant-0000 (4760 MW) and plant-0001 (3000 MW)
        result = sim.run_power_scenario(
            generation_changes={
                "plant-0000": 1.0,
                "plant-0001": 1.0,
            }
        )

        assert result.total_generation_available_mw < 22000.0
        assert len(result.affected_regions) > 0
        assert len(result.constraint_violations) > 0

    def test_available_alternatives_reserve_boost(self) -> None:
        sim = PowerSimulator()
        res_baseline = sim.run_power_scenario()
        res_with_alt = sim.run_power_scenario(
            available_alternatives=["plant-0004", "plant-0006"]
        )

        assert res_with_alt.total_generation_available_mw >= res_baseline.total_generation_available_mw
