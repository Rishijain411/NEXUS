"""NEXUS Cascade Propagation Configuration.

Configurable thresholds for the cascade propagation engine.
All thresholds are documented as MODELING ASSUMPTIONS —
they are not verified against CEA operational data.
"""

from __future__ import annotations

from pydantic import BaseModel, Field


class CascadeConfig(BaseModel):
    """Configuration for cascade propagation thresholds.

    All thresholds are MODELING ASSUMPTIONS. They define how disruptions
    propagate through the infrastructure dependency graph. Adjust these
    values to explore sensitivity of cascade results.

    Default values are designed to produce plausible (not validated)
    cascade scenarios for demonstration purposes.
    """

    # ── Inventory decline thresholds ──────────────────────────────

    generation_reduction_critical_days: float = Field(
        default=3.0,
        gt=0.0,
        description=(
            "MODELING ASSUMPTION: If days_to_critical < this value, "
            "generation is reduced by generation_reduction_critical_fraction. "
            "Not verified against CEA operational thresholds."
        ),
    )
    generation_reduction_high_days: float = Field(
        default=7.0,
        gt=0.0,
        description=(
            "MODELING ASSUMPTION: If days_to_critical < this value, "
            "generation is reduced by generation_reduction_high_fraction."
        ),
    )
    generation_reduction_medium_days: float = Field(
        default=14.0,
        gt=0.0,
        description=(
            "MODELING ASSUMPTION: If days_to_critical < this value, "
            "generation is reduced by generation_reduction_medium_fraction."
        ),
    )

    # ── Generation reduction fractions ────────────────────────────

    generation_reduction_critical_fraction: float = Field(
        default=0.80,
        ge=0.0, le=1.0,
        description=(
            "MODELING ASSUMPTION: Fraction of capacity lost when stock "
            "is below critical_days threshold."
        ),
    )
    generation_reduction_high_fraction: float = Field(
        default=0.40,
        ge=0.0, le=1.0,
        description="Fraction of capacity lost when stock is below high_days threshold.",
    )
    generation_reduction_medium_fraction: float = Field(
        default=0.15,
        ge=0.0, le=1.0,
        description="Fraction of capacity lost when stock is below medium_days threshold.",
    )

    # ── Cascade limits ────────────────────────────────────────────

    max_propagation_depth: int = Field(
        default=5,
        ge=1, le=20,
        description="Maximum number of hops in cascade propagation.",
    )
    default_stock_days: float = Field(
        default=20.0,
        gt=0.0,
        description=(
            "MODELING ASSUMPTION: Default coal stock days when actual "
            "inventory data is unavailable."
        ),
    )
    default_critical_threshold: float = Field(
        default=7.0,
        gt=0.0,
        description="Default critical stock threshold in days.",
    )
    default_daily_consumption_tonnes: float = Field(
        default=15_000.0,
        gt=0.0,
        description=(
            "MODELING ASSUMPTION: Default daily coal consumption when "
            "plant-specific data is unavailable. Based on ~1000 MW plant."
        ),
    )

    # ── Timeline configuration ────────────────────────────────────

    hourly_resolution_hours: int = Field(
        default=72,
        ge=1,
        description="Number of hours to use hourly resolution in timeline.",
    )
