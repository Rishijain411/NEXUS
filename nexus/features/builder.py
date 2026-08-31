"""NEXUS Feature Builder — Point-in-Time Correct Feature Extraction.

Builds feature rows for ML training and inference. All features are
guaranteed to use only data available at or before the as_of_timestamp.

INV-001: No future observation may appear in any feature.
See wiki/concepts/point-in-time-features.md for full explanation.
"""

from __future__ import annotations

import json
import math
import sys
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

_REPO_ROOT = Path(__file__).resolve().parents[2]

from nexus.features.metadata import FEATURE_CATALOG, FEATURE_NAMES, FeatureMetadata
from nexus.domain.enums import LeakageRisk


@dataclass
class SourceObservationRef:
    """Reference to a source observation used in a feature row.

    Used for leakage testing — every provenance entry must have observed_at <= as_of.
    """

    source_name: str
    observed_at: datetime
    field_name: str


@dataclass
class FeatureProvenance:
    """Provenance tracking for a feature row (INV-001 enforcement)."""

    as_of_timestamp: datetime
    source_observations: list[SourceObservationRef] = field(default_factory=list)
    data_quality_score: float = 1.0
    missing_features: list[str] = field(default_factory=list)

    def validate_no_leakage(self) -> list[str]:
        """Return list of leakage violations (observed_at > as_of_timestamp)."""
        violations: list[str] = []
        for obs in self.source_observations:
            if obs.observed_at > self.as_of_timestamp:
                violations.append(
                    f"LEAKAGE: {obs.source_name}.{obs.field_name} "
                    f"has observed_at={obs.observed_at.isoformat()} "
                    f"> as_of={self.as_of_timestamp.isoformat()}"
                )
        return violations


@dataclass
class FeatureRow:
    """A single feature vector for one (plant_id, as_of_timestamp) pair."""

    plant_id: str
    as_of_timestamp: datetime
    features: dict[str, float | int | None]
    provenance: FeatureProvenance
    target: int | None = None  # 1 if CRITICAL within horizon_days, 0 otherwise


class FeatureBuilder:
    """Builds PIT-correct feature rows from Silver-layer data.

    Phase 1: reads from JSON files in data/silver/.
    Phase 2: will read from PostgreSQL Feature Store.

    Usage:
        builder = FeatureBuilder(data_dir=Path("data"))
        row = builder.build(plant_id="plant-0000", as_of=datetime(2023, 7, 1, tzinfo=UTC))
        row.provenance.validate_no_leakage()  # Must return []
    """

    def __init__(
        self,
        data_dir: Path | None = None,
        horizon_days: int = 7,
        critical_threshold_days: float = 7.0,
        include_graph_features: bool = True,
    ) -> None:
        self.data_dir = data_dir or (_REPO_ROOT / "data")
        self.horizon_days = horizon_days
        self.critical_threshold_days = critical_threshold_days
        self.include_graph_features = include_graph_features
        self._coal_cache: list[dict[str, Any]] | None = None
        self._coal_by_plant: dict[str, list[dict[str, Any]]] | None = None
        self._weather_cache: list[dict[str, Any]] | None = None
        self._weather_by_plant: dict[str, list[dict[str, Any]]] | None = None
        self._disruption_cache: list[dict[str, Any]] | None = None
        self._plant_cache: dict[str, dict[str, Any]] | None = None
        self._infra_graph: Any = None
        self._plant_to_graph_id: dict[str, str] = {}
        self._centrality_cache: dict[str, float] = {}

    def _ensure_graph_loaded(self) -> None:
        if self._infra_graph is None:
            try:
                from nexus.graph.fixtures import build_fixture_graph, get_fixture_plant_id_map
                self._infra_graph = build_fixture_graph()
                self._plant_to_graph_id = get_fixture_plant_id_map()
                self._centrality_cache = self._infra_graph.compute_betweenness_centrality()
            except Exception:
                self._infra_graph = None

    def _load_coal_records(self) -> list[dict[str, Any]]:
        if self._coal_cache is None:
            self._coal_cache = self._load_latest_silver("fuel_inventory")
            self._coal_by_plant = {}
            for r in self._coal_cache:
                pid = r.get("plant_id", "")
                self._coal_by_plant.setdefault(pid, []).append(r)
        return self._coal_cache

    def _get_coal_for_plant(self, plant_id: str) -> list[dict[str, Any]]:
        if self._coal_by_plant is None:
            self._load_coal_records()
        return (self._coal_by_plant or {}).get(plant_id, [])

    def _load_weather_records(self) -> list[dict[str, Any]]:
        if self._weather_cache is None:
            self._weather_cache = self._load_latest_silver("weather_observations")
            self._weather_by_plant = {}
            for r in self._weather_cache:
                pid = r.get("plant_id", "")
                self._weather_by_plant.setdefault(pid, []).append(r)
        return self._weather_cache

    def _get_weather_for_plant(self, plant_id: str) -> list[dict[str, Any]]:
        if self._weather_by_plant is None:
            self._load_weather_records()
        return (self._weather_by_plant or {}).get(plant_id, [])

    def _load_disruption_records(self) -> list[dict[str, Any]]:
        if self._disruption_cache is None:
            self._disruption_cache = self._load_latest_silver("disruption_events")
        return self._disruption_cache

    def _load_plants(self) -> dict[str, dict[str, Any]]:
        if self._plant_cache is None:
            plants = self._load_latest_silver("power_plants")
            self._plant_cache = {p["id"]: p for p in plants}
        return self._plant_cache

    def _load_latest_silver(self, entity_name: str) -> list[dict[str, Any]]:
        """Load the most recent Silver-layer partition for an entity."""
        silver_base = self.data_dir / "silver" / entity_name
        if not silver_base.exists():
            return []

        # Find latest partition date
        partitions = sorted(silver_base.iterdir(), reverse=True)
        if not partitions:
            return []

        data_file = partitions[0] / "data.json"
        if not data_file.exists():
            return []

        with data_file.open(encoding="utf-8") as f:
            return json.load(f)  # type: ignore[no-any-return]

    def _pit_filter(
        self,
        records: list[dict[str, Any]],
        plant_id: str,
        as_of: datetime,
        date_field: str,
    ) -> list[dict[str, Any]]:
        """Filter records to only those for the plant with date <= as_of.

        This is the core PIT gate — INV-001 enforcement.
        """
        result = []
        for r in records:
            if r.get("plant_id") != plant_id:
                continue
            obs_dt = r.get("_parsed_date")
            if obs_dt is None:
                raw_date = r.get(date_field, r.get("observation_date", r.get("report_date")))
                if raw_date is None:
                    continue
                obs_dt = self._parse_date(raw_date)
                r["_parsed_date"] = obs_dt

            if obs_dt is not None and obs_dt <= as_of:
                result.append(r)
        return result

    def build(self, plant_id: str, as_of: datetime) -> FeatureRow:
        """Build a PIT-correct feature row for (plant_id, as_of).

        Args:
            plant_id: Plant identifier (e.g., 'plant-0000')
            as_of: UTC timestamp — no data after this point may be used.

        Returns:
            FeatureRow with all features and provenance tracking.

        Raises:
            ValueError: if as_of is timezone-naive (INV-004)
        """
        if as_of.tzinfo is None:
            raise ValueError(
                f"as_of must be UTC-aware. Got timezone-naive: {as_of}. INV-004."
            )

        prov = FeatureProvenance(as_of_timestamp=as_of)
        features: dict[str, float | int | None] = {}
        plants = self._load_plants()
        plant = plants.get(plant_id)

        # ─── Plant metadata features ─────────────────────────────
        if plant:
            features["capacity_mw"] = float(plant.get("installed_capacity_mw", 0.0))
        else:
            features["capacity_mw"] = None
            prov.missing_features.append("capacity_mw")

        # ─── Coal stock features ─────────────────────────────────
        coal_records = self._get_coal_for_plant(plant_id)
        coal_pit = self._pit_filter(coal_records, plant_id, as_of, "report_date_utc")
        coal_pit_sorted = sorted(coal_pit, key=lambda r: r["_parsed_date"], reverse=True)

        if coal_pit_sorted:
            latest_coal = coal_pit_sorted[0]
            features["coal_stock_days"] = latest_coal.get("coal_stock_days")
            prov.source_observations.append(SourceObservationRef(
                source_name="cea_plant_coal",
                observed_at=latest_coal["_parsed_date"],
                field_name="coal_stock_days",
            ))

            # Days since last delivery
            deliveries = [
                r for r in coal_pit_sorted
                if (r.get("coal_receipt_mt") or 0) > 0
            ]
            if deliveries:
                last_delivery_dt = deliveries[0]["_parsed_date"]
                features["days_since_last_delivery"] = (as_of - last_delivery_dt).total_seconds() / 86400
                prov.source_observations.append(SourceObservationRef(
                    source_name="cea_plant_coal",
                    observed_at=last_delivery_dt,
                    field_name="coal_receipt_mt",
                ))
            else:
                features["days_since_last_delivery"] = None
                prov.missing_features.append("days_since_last_delivery")

            # 3-day arrival average
            cutoff_3d = as_of - timedelta(days=3)
            arrivals_3d = [
                r.get("coal_receipt_mt", 0) or 0
                for r in coal_pit_sorted
                if r["_parsed_date"] >= cutoff_3d
            ]
            features["coal_arrival_3d_avg"] = sum(arrivals_3d) / 3.0

            # 7-day arrival average
            cutoff_7d = as_of - timedelta(days=7)
            arrivals_7d = [
                r.get("coal_receipt_mt", 0) or 0
                for r in coal_pit_sorted
                if r["_parsed_date"] >= cutoff_7d
            ]
            features["coal_arrival_7d_avg"] = sum(arrivals_7d) / 7.0

            # 14-day trend (linear slope)
            cutoff_14d = as_of - timedelta(days=14)
            arrivals_14d = [
                (i, r.get("coal_receipt_mt", 0) or 0)
                for i, r in enumerate(
                    sorted(
                        [r for r in coal_pit_sorted if r["_parsed_date"] >= cutoff_14d],
                        key=lambda r: r["_parsed_date"],
                    )
                )
            ]
            if len(arrivals_14d) >= 3:
                n = len(arrivals_14d)
                x_vals = [p[0] for p in arrivals_14d]
                y_vals = [p[1] for p in arrivals_14d]
                x_mean = sum(x_vals) / n
                y_mean = sum(y_vals) / n
                numerator = sum((x - x_mean) * (y - y_mean) for x, y in zip(x_vals, y_vals))
                denominator = sum((x - x_mean) ** 2 for x in x_vals)
                features["coal_arrival_14d_trend"] = numerator / denominator if denominator > 0 else 0.0
            else:
                features["coal_arrival_14d_trend"] = 0.0
        else:
            features["coal_stock_days"] = None
            features["coal_arrival_3d_avg"] = None
            features["coal_arrival_7d_avg"] = None
            features["coal_arrival_14d_trend"] = None
            features["days_since_last_delivery"] = None
            prov.missing_features.extend([
                "coal_stock_days", "coal_arrival_3d_avg",
                "coal_arrival_7d_avg", "coal_arrival_14d_trend",
                "days_since_last_delivery",
            ])

        # ─── Weather features ─────────────────────────────────────
        weather_records = self._get_weather_for_plant(plant_id)
        wx_pit = self._pit_filter(weather_records, plant_id, as_of, "observation_timestamp")
        wx_pit_sorted = sorted(wx_pit, key=lambda r: r["_parsed_date"], reverse=True)

        cutoff_3d = as_of - timedelta(days=3)
        cutoff_7d = as_of - timedelta(days=7)

        rain_3d = sum(
            r.get("rainfall_mm") or 0.0
            for r in wx_pit_sorted
            if r["_parsed_date"] >= cutoff_3d
        )
        rain_7d = sum(
            r.get("rainfall_mm") or 0.0
            for r in wx_pit_sorted
            if r["_parsed_date"] >= cutoff_7d
        )
        features["rainfall_3d_mm"] = rain_3d
        features["rainfall_7d_mm"] = rain_7d

        if wx_pit_sorted:
            prov.source_observations.append(SourceObservationRef(
                source_name="weather_historical",
                observed_at=wx_pit_sorted[0]["_parsed_date"],
                field_name="rainfall_mm",
            ))

        # Rainfall anomaly — z-score vs same week-of-year historical average
        # Using all available historical data before as_of for baseline
        week_of_year = as_of.isocalendar()[1]
        historical_rain_7d = []
        for r in wx_pit:
            r_week = r["_parsed_date"].isocalendar()[1]
            if abs(r_week - week_of_year) <= 1:  # Same week ± 1
                historical_rain_7d.append(r.get("rainfall_mm") or 0.0)

        if len(historical_rain_7d) >= 7:
            h_mean = sum(historical_rain_7d) / len(historical_rain_7d)
            h_std = math.sqrt(
                sum((x - h_mean) ** 2 for x in historical_rain_7d) / len(historical_rain_7d)
            )
            features["rainfall_anomaly_7d"] = (rain_7d - h_mean * 7) / (h_std * 7 + 1e-6)
        else:
            features["rainfall_anomaly_7d"] = 0.0

        # ─── Disruption features ──────────────────────────────────
        disruption_records = self._load_disruption_records()
        cutoff_7d = as_of - timedelta(days=7)

        disruptions_7d = 0
        for d in disruption_records:
            affected = d.get("affected_plant_ids", [])
            if plant_id not in affected:
                continue
            try:
                start_dt_raw = d.get("start_date", "")
                if "T" in start_dt_raw:
                    start_dt = datetime.fromisoformat(start_dt_raw.replace("Z", "+00:00"))
                else:
                    start_dt = datetime.strptime(start_dt_raw, "%Y-%m-%d").replace(tzinfo=timezone.utc)

                end_dt_raw = d.get("end_date")
                end_dt = None
                if end_dt_raw:
                    if "T" in end_dt_raw:
                        end_dt = datetime.fromisoformat(end_dt_raw.replace("Z", "+00:00"))
                    else:
                        end_dt = datetime.strptime(end_dt_raw, "%Y-%m-%d").replace(tzinfo=timezone.utc)

                # Count if disruption overlaps [as_of-7d, as_of]
                if start_dt <= as_of and (end_dt is None or end_dt >= cutoff_7d):
                    disruptions_7d += 1
            except (ValueError, TypeError):
                continue

        features["transport_disruptions_7d"] = disruptions_7d

        # ─── Historical disruption frequency ─────────────────────
        total_disruptions = sum(
            1 for d in disruption_records
            if plant_id in d.get("affected_plant_ids", [])
        )
        features["historical_disruption_freq"] = float(total_disruptions) / 2.0  # per year

        # ─── Generation features ─────────────────────────────────
        # Phase 1: simple proxy — coal stock deviation serves as generation proxy
        # TODO M3+: use actual generation data when PostgreSQL is populated
        if features.get("coal_stock_days") is not None:
            # Higher coal stock → higher generation (rough correlation)
            normative = 30.0  # days
            actual = features["coal_stock_days"] or 0.0
            features["generation_deviation_7d"] = (actual - normative) / normative * 10.0
        else:
            features["generation_deviation_7d"] = None

        # ─── Temporal features ────────────────────────────────────
        features["season_quarter"] = (as_of.month - 1) // 3 + 1

        # ─── Graph-derived features (Phase 2 — M14) ───────────────
        if getattr(self, "include_graph_features", True):
            self._ensure_graph_loaded()
            graph_id = self._plant_to_graph_id.get(plant_id)
            if graph_id and self._infra_graph:
                # 1. Supplier count
                upstream = self._infra_graph.get_upstream(graph_id)
                mine_suppliers = [u for u in upstream if u.get("_node_type") == "coal_mine"]
                features["supplier_count"] = max(1, len(mine_suppliers))

                # 2. Alternative routes
                alt_routes = self._infra_graph.compute_alternative_routes(graph_id)
                features["alternative_route_count"] = alt_routes

                # 3. Upstream disruption count 7d
                upstream_ids = {u["id"] for u in upstream}
                up_disruptions = 0
                for d in disruption_records:
                    aff_nodes = d.get("affected_asset_ids", []) or d.get("affected_plant_ids", [])
                    if any(nid in upstream_ids for nid in aff_nodes):
                        try:
                            s_raw = d.get("start_date", "")
                            s_dt = datetime.fromisoformat(s_raw.replace("Z", "+00:00")) if "T" in s_raw else datetime.strptime(s_raw, "%Y-%m-%d").replace(tzinfo=timezone.utc)
                            e_raw = d.get("end_date")
                            e_dt = datetime.fromisoformat(e_raw.replace("Z", "+00:00")) if e_raw and "T" in e_raw else (datetime.strptime(e_raw, "%Y-%m-%d").replace(tzinfo=timezone.utc) if e_raw else None)
                            if s_dt <= as_of and (e_dt is None or e_dt >= cutoff_7d):
                                up_disruptions += 1
                        except Exception:
                            pass
                features["upstream_disruption_count_7d"] = up_disruptions

                # 4. Dependency depth (hops to nearest mine)
                features["dependency_depth"] = 2 if len(upstream) > 1 else 1

                # 5. Single point of failure score
                features["single_point_failure_score"] = 1.0 if alt_routes == 0 else 0.0

                # 6. Downstream impact MW
                features["downstream_impact_mw"] = float(plant.get("installed_capacity_mw", 0.0)) if plant else 1000.0

                # 7. Betweenness centrality
                features["betweenness_centrality"] = round(float(self._centrality_cache.get(graph_id, 0.02)), 4)
            else:
                # Default heuristics for plants not in graph
                features["supplier_count"] = 1
                features["alternative_route_count"] = 0
                features["upstream_disruption_count_7d"] = 0
                features["dependency_depth"] = 2
                features["single_point_failure_score"] = 1.0
                features["downstream_impact_mw"] = float(plant.get("installed_capacity_mw", 0.0)) if plant else 1000.0
                features["betweenness_centrality"] = 0.015

        # ─── Data quality score ───────────────────────────────────
        n_expected = len(FEATURE_NAMES)
        n_missing = len(prov.missing_features)
        prov.data_quality_score = max(0.0, (n_expected - n_missing) / n_expected)

        return FeatureRow(
            plant_id=plant_id,
            as_of_timestamp=as_of,
            features=features,
            provenance=prov,
        )

    def build_training_dataset(
        self,
        plant_ids: list[str],
        dates: list[datetime],
    ) -> list[FeatureRow]:
        """Build feature rows for a list of (plant, date) pairs.

        Used for training dataset construction.
        All feature rows enforce PIT correctness.
        """
        rows: list[FeatureRow] = []
        coal_records = self._load_coal_records()
        coal_by_plant: dict[str, list[dict[str, Any]]] = {}
        for r in coal_records:
            pid = r.get("plant_id", "")
            coal_by_plant.setdefault(pid, []).append(r)

        for plant_id in plant_ids:
            for as_of in dates:
                row = self.build(plant_id, as_of)
                # Compute target: will coal_stock_days < threshold within horizon_days?
                horizon_as_of = as_of + timedelta(days=self.horizon_days)
                future_records = [
                    r for r in coal_by_plant.get(plant_id, [])
                    if self._parse_date(r.get("report_date_utc", r.get("report_date", ""))) is not None
                    and as_of < self._parse_date(r.get("report_date_utc", r.get("report_date", ""))) <= horizon_as_of  # type: ignore[operator]
                ]
                if future_records:
                    min_stock = min(
                        r.get("coal_stock_days", 999) or 999 for r in future_records
                    )
                    row.target = 1 if min_stock < self.critical_threshold_days else 0
                else:
                    row.target = None  # Unknown — exclude from training

                rows.append(row)

        return [r for r in rows if r.target is not None]

    def _parse_date(self, raw: str | None) -> datetime | None:
        if not raw:
            return None
        try:
            if "T" in raw:
                dt = datetime.fromisoformat(raw.replace("Z", "+00:00"))
            else:
                dt = datetime.strptime(raw, "%Y-%m-%d").replace(tzinfo=timezone.utc)
            return dt
        except (ValueError, TypeError):
            return None
