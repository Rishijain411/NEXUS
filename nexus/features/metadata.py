"""NEXUS Feature Metadata — FeatureMetadata and related types.

Every feature must have a FeatureMetadata declaration documenting:
- name, definition, source, observed_at_semantics
- transformation, dtype, units, leakage_risk

See wiki/concepts/temporal-leakage.md and point-in-time-features.md.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from nexus.domain.enums import LeakageRisk


@dataclass(frozen=True)
class FeatureMetadata:
    """Complete documentation for a single feature.

    Every feature in the NEXUS feature set must have a corresponding
    FeatureMetadata instance. This is the machine-readable feature catalog.
    """

    name: str
    definition: str
    source: str  # Source table/field this feature is computed from
    observed_at_semantics: str  # How the as_of timestamp applies to this feature
    transformation: str  # How the raw value is transformed
    dtype: str  # Python type: 'float', 'int', 'bool'
    units: str | None
    leakage_risk: LeakageRisk
    lookback_days: int | None = None  # How many days back the feature looks


# ─────────────────────────────────────────────────────────────────
# NEXUS Phase 1 Feature Catalog
# ─────────────────────────────────────────────────────────────────

FEATURE_CATALOG: list[FeatureMetadata] = [
    FeatureMetadata(
        name="coal_stock_days",
        definition="Days of coal remaining at the plant as of as_of_timestamp",
        source="fuel_inventory.coal_stock_days",
        observed_at_semantics="Most recent observation with observed_at <= as_of_timestamp",
        transformation="Latest point-in-time value",
        dtype="float",
        units="days",
        leakage_risk=LeakageRisk.HIGH,
        lookback_days=1,
    ),
    FeatureMetadata(
        name="coal_arrival_3d_avg",
        definition="Average daily coal receipts over the 3 days ending at as_of_timestamp",
        source="fuel_delivery.coal_received_tonnes",
        observed_at_semantics="Sum of deliveries with observed_at in [as_of-3d, as_of]",
        transformation="SUM(coal_received_tonnes) / 3",
        dtype="float",
        units="MT/day",
        leakage_risk=LeakageRisk.LOW,
        lookback_days=3,
    ),
    FeatureMetadata(
        name="coal_arrival_7d_avg",
        definition="Average daily coal receipts over the 7 days ending at as_of_timestamp",
        source="fuel_delivery.coal_received_tonnes",
        observed_at_semantics="Sum of deliveries with observed_at in [as_of-7d, as_of]",
        transformation="SUM(coal_received_tonnes) / 7",
        dtype="float",
        units="MT/day",
        leakage_risk=LeakageRisk.LOW,
        lookback_days=7,
    ),
    FeatureMetadata(
        name="coal_arrival_14d_trend",
        definition="Linear slope of daily coal arrivals over 14 days before as_of_timestamp",
        source="fuel_delivery.coal_received_tonnes",
        observed_at_semantics="OLS slope of (day_number, daily_delivery_mt) for last 14 days",
        transformation="Linear regression slope (MT/day per day)",
        dtype="float",
        units="MT/day/day",
        leakage_risk=LeakageRisk.LOW,
        lookback_days=14,
    ),
    FeatureMetadata(
        name="rainfall_3d_mm",
        definition="Total rainfall at plant location over 3 days before as_of_timestamp",
        source="weather_observations.rainfall_mm",
        observed_at_semantics="SUM of rainfall for observations in [as_of-3d, as_of]",
        transformation="SUM(rainfall_mm)",
        dtype="float",
        units="mm",
        leakage_risk=LeakageRisk.LOW,
        lookback_days=3,
    ),
    FeatureMetadata(
        name="rainfall_7d_mm",
        definition="Total rainfall at plant location over 7 days before as_of_timestamp",
        source="weather_observations.rainfall_mm",
        observed_at_semantics="SUM of rainfall for observations in [as_of-7d, as_of]",
        transformation="SUM(rainfall_mm)",
        dtype="float",
        units="mm",
        leakage_risk=LeakageRisk.LOW,
        lookback_days=7,
    ),
    FeatureMetadata(
        name="rainfall_anomaly_7d",
        definition="Z-score of 7-day rainfall vs historical same-week average",
        source="weather_observations.rainfall_mm",
        observed_at_semantics="Historical mean/std computed from training period only",
        transformation="(7d_rainfall - historical_mean) / historical_std",
        dtype="float",
        units="z-score",
        leakage_risk=LeakageRisk.MEDIUM,
        lookback_days=7,
    ),
    FeatureMetadata(
        name="transport_disruptions_7d",
        definition="Count of active disruption events affecting this plant in the last 7 days",
        source="disruption_events",
        observed_at_semantics="COUNT of events with start_time <= as_of and end_time >= as_of-7d",
        transformation="COUNT(*)",
        dtype="int",
        units="count",
        leakage_risk=LeakageRisk.LOW,
        lookback_days=7,
    ),
    FeatureMetadata(
        name="generation_deviation_7d",
        definition="Deviation of 7-day average PLF from 90-day rolling mean PLF",
        source="power_generation_observations.plant_load_factor_pct",
        observed_at_semantics="Observations with observed_at in [as_of-90d, as_of]",
        transformation="7d_avg_plf - 90d_rolling_mean_plf",
        dtype="float",
        units="percentage points",
        leakage_risk=LeakageRisk.MEDIUM,
        lookback_days=90,
    ),
    FeatureMetadata(
        name="historical_disruption_freq",
        definition="Plant-level disruption frequency over the 2 years before training cutoff",
        source="disruption_events",
        observed_at_semantics="Computed once from training data — constant per plant per fold",
        transformation="COUNT(disruptions) / 730 days",
        dtype="float",
        units="events/year",
        leakage_risk=LeakageRisk.LOW,
        lookback_days=730,
    ),
    FeatureMetadata(
        name="season_quarter",
        definition="Calendar quarter of the prediction timestamp (1=Jan-Mar, 4=Oct-Dec)",
        source="prediction_timestamp",
        observed_at_semantics="Derived from as_of_timestamp.month",
        transformation="ceil(month / 3)",
        dtype="int",
        units="quarter",
        leakage_risk=LeakageRisk.LOW,
        lookback_days=None,
    ),
    FeatureMetadata(
        name="days_since_last_delivery",
        definition="Number of days since the most recent coal delivery before as_of_timestamp",
        source="fuel_delivery.observed_at",
        observed_at_semantics="MAX(observed_at) where observed_at <= as_of_timestamp",
        transformation="(as_of_timestamp - MAX(delivery_date)).days",
        dtype="float",
        units="days",
        leakage_risk=LeakageRisk.HIGH,
        lookback_days=30,
    ),
    FeatureMetadata(
        name="capacity_mw",
        definition="Installed generation capacity of the plant in MW (time-invariant)",
        source="power_plants.installed_capacity_mw",
        observed_at_semantics="Static plant attribute — no temporal gating needed",
        transformation="Raw value",
        dtype="float",
        units="MW",
        leakage_risk=LeakageRisk.LOW,
        lookback_days=None,
    ),
]

FEATURE_NAMES: list[str] = [f.name for f in FEATURE_CATALOG]


# ─────────────────────────────────────────────────────────────────
# NEXUS Phase 2 Graph-Derived Feature Catalog (M14)
# ─────────────────────────────────────────────────────────────────

GRAPH_FEATURE_CATALOG: list[FeatureMetadata] = [
    FeatureMetadata(
        name="supplier_count",
        definition="Number of distinct upstream coal mine supply sources in graph",
        source="infrastructure_graph.get_upstream",
        observed_at_semantics="Graph topology invariant / slow-moving infrastructure",
        transformation="COUNT(DISTINCT upstream_mines)",
        dtype="int",
        units="count",
        leakage_risk=LeakageRisk.LOW,
    ),
    FeatureMetadata(
        name="alternative_route_count",
        definition="Number of alternative backup freight delivery routes available",
        source="infrastructure_graph.compute_alternative_routes",
        observed_at_semantics="Graph topology property",
        transformation="compute_alternative_routes(node_id)",
        dtype="int",
        units="count",
        leakage_risk=LeakageRisk.LOW,
    ),
    FeatureMetadata(
        name="upstream_disruption_count_7d",
        definition="Count of disruptions in upstream supply chain nodes within last 7 days",
        source="disruption_events + infrastructure_graph",
        observed_at_semantics="COUNT of disruptions at upstream nodes with start <= as_of and end >= as_of-7d",
        transformation="COUNT(upstream_disruptions)",
        dtype="int",
        units="count",
        leakage_risk=LeakageRisk.LOW,
        lookback_days=7,
    ),
    FeatureMetadata(
        name="dependency_depth",
        definition="Shortest network path hops to the nearest coal mine supplier",
        source="infrastructure_graph.shortest_path_length",
        observed_at_semantics="Graph topology metric",
        transformation="MIN(hops_to_mine)",
        dtype="int",
        units="hops",
        leakage_risk=LeakageRisk.LOW,
    ),
    FeatureMetadata(
        name="single_point_failure_score",
        definition="1.0 if asset has only 1 supply route and is vulnerable as single point of failure",
        source="infrastructure_graph.find_single_points_of_failure",
        observed_at_semantics="Graph topology fragility index",
        transformation="1.0 if alternative_routes == 0 else 0.0",
        dtype="float",
        units="score",
        leakage_risk=LeakageRisk.LOW,
    ),
    FeatureMetadata(
        name="downstream_impact_mw",
        definition="Total generation capacity at risk depending on this node",
        source="infrastructure_graph + power_plants.installed_capacity_mw",
        observed_at_semantics="Static / slow-moving capacity aggregation",
        transformation="SUM(downstream_plants.capacity_mw)",
        dtype="float",
        units="MW",
        leakage_risk=LeakageRisk.LOW,
    ),
    FeatureMetadata(
        name="betweenness_centrality",
        definition="Normalized network betweenness centrality measuring supply chain criticality",
        source="infrastructure_graph.compute_betweenness_centrality",
        observed_at_semantics="Normalized graph-level structural property",
        transformation="betweenness_centrality(graph)[node_id]",
        dtype="float",
        units="score",
        leakage_risk=LeakageRisk.LOW,
    ),
]

GRAPH_FEATURE_NAMES: list[str] = [f.name for f in GRAPH_FEATURE_CATALOG]

ALL_FEATURE_CATALOG: list[FeatureMetadata] = FEATURE_CATALOG + GRAPH_FEATURE_CATALOG
ALL_FEATURE_NAMES: list[str] = [f.name for f in ALL_FEATURE_CATALOG]

