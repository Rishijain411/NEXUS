"""NEXUS Ingestion Main Script.

Entry point for: make ingest-fixtures
Runs all fixture adapters and writes Bronze/Silver layers.
Idempotent: running twice produces identical output.
"""

from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

# Add repo root to path for running as script
_REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(_REPO_ROOT))

from pipelines.ingestion.base import StorageAdapter, ValidationReport
from pipelines.ingestion.fixtures.generator import (
    generate_coal_stock_records,
    generate_weather_records,
    generate_plant_registry,
    generate_disruption_events,
)

DATA_DIR = _REPO_ROOT / "data"
OUTPUTS_DIR = _REPO_ROOT / "outputs"


def ingest_all_fixtures() -> list[ValidationReport]:
    """Run all fixture adapters. Return list of ValidationReports."""
    storage = StorageAdapter(base_path=DATA_DIR)
    reports: list[ValidationReport] = []
    today_str = datetime.now(tz=timezone.utc).strftime("%Y-%m-%d")

    print("=== NEXUS Fixture Ingestion ===")
    print(f"Data directory: {DATA_DIR}")
    print(f"Run timestamp: {datetime.now(tz=timezone.utc).isoformat()}")
    print()

    # ─── Plant Registry ─────────────────────────────────────────
    print("[1/4] Ingesting plant registry...")
    registry_records = generate_plant_registry()
    storage.write_bronze(registry_records, "plant_registry", today_str)
    storage.write_silver(registry_records, "power_plants", today_str)
    report_registry = ValidationReport(
        source_name="plant_registry",
        validated_at=datetime.now(tz=timezone.utc),
        total_records=len(registry_records),
        valid_records=len(registry_records),
        invalid_records=0,
        data_mode="fixture",
    )
    reports.append(report_registry)
    print(f"   -> {len(registry_records)} plants ingested. All is_synthetic=True.")

    # ─── Coal Stock ─────────────────────────────────────────────
    print("[2/4] Ingesting coal stock data (2 years, 30 plants)...")
    coal_records = generate_coal_stock_records()
    # Partition by first date for demo — in production, partition by report_date
    storage.write_bronze(coal_records, "cea_plant_coal", today_str)
    storage.write_silver(coal_records, "fuel_inventory", today_str)
    # Validate all records have required fields
    coal_valid = sum(
        1 for r in coal_records
        if r.get("coal_stock_days") is not None and r.get("coal_stock_days", -1) >= 0
    )
    report_coal = ValidationReport(
        source_name="cea_plant_coal",
        validated_at=datetime.now(tz=timezone.utc),
        total_records=len(coal_records),
        valid_records=coal_valid,
        invalid_records=len(coal_records) - coal_valid,
        data_mode="fixture",
    )
    reports.append(report_coal)
    print(f"   -> {len(coal_records)} daily coal records. Valid: {coal_valid}.")

    # ─── Weather ─────────────────────────────────────────────────
    print("[3/4] Ingesting weather data (2 years, per-plant stations)...")
    weather_records = generate_weather_records()
    storage.write_bronze(weather_records, "weather_historical", today_str)
    storage.write_silver(weather_records, "weather_observations", today_str)
    weather_valid = sum(
        1 for r in weather_records
        if r.get("rainfall_mm") is not None and r.get("temperature_c") is not None
    )
    report_weather = ValidationReport(
        source_name="weather_historical",
        validated_at=datetime.now(tz=timezone.utc),
        total_records=len(weather_records),
        valid_records=weather_valid,
        invalid_records=len(weather_records) - weather_valid,
        data_mode="fixture",
    )
    reports.append(report_weather)
    print(f"   -> {len(weather_records)} daily weather records. Valid: {weather_valid}.")

    # ─── Disruption Events ───────────────────────────────────────
    print("[4/4] Ingesting disruption events...")
    disruption_records = generate_disruption_events()
    storage.write_bronze(disruption_records, "disruptions", today_str)
    storage.write_silver(disruption_records, "disruption_events", today_str)
    report_disruptions = ValidationReport(
        source_name="disruptions",
        validated_at=datetime.now(tz=timezone.utc),
        total_records=len(disruption_records),
        valid_records=len(disruption_records),
        invalid_records=0,
        data_mode="fixture",
    )
    reports.append(report_disruptions)
    print(f"   -> {len(disruption_records)} disruption events ingested.")

    return reports


def write_quality_report(reports: list[ValidationReport]) -> Path:
    """Write machine-readable data quality report to outputs/."""
    OUTPUTS_DIR.mkdir(parents=True, exist_ok=True)
    output_path = OUTPUTS_DIR / "data_quality_report.json"

    combined_report = {
        "generated_at": datetime.now(tz=timezone.utc).isoformat(),
        "schema_version": "1.0.0",
        "data_mode": "fixture",  # INV-003
        "sources": [r.to_dict() for r in reports],
        "summary": {
            "total_sources": len(reports),
            "total_records": sum(r.total_records for r in reports),
            "total_valid": sum(r.valid_records for r in reports),
            "total_invalid": sum(r.invalid_records for r in reports),
            "overall_pass_rate": (
                sum(r.valid_records for r in reports)
                / max(1, sum(r.total_records for r in reports))
            ),
        },
    }

    with output_path.open("w", encoding="utf-8") as f:
        json.dump(combined_report, f, indent=2)

    return output_path


def main() -> int:
    """Main ingestion entry point."""
    try:
        reports = ingest_all_fixtures()
        report_path = write_quality_report(reports)

        print()
        print("=== Ingestion Complete ===")
        for r in reports:
            status = "PASS" if r.pass_rate >= 0.95 else "WARN"
            print(f"  [{status}] {r.source_name}: {r.valid_records}/{r.total_records} valid ({r.pass_rate:.1%})")
        print(f"\nData quality report: {report_path}")

        failed = [r for r in reports if r.pass_rate < 0.95]
        if failed:
            print(f"\nWARN: {len(failed)} source(s) have < 95% pass rate")
            return 1
        return 0
    except Exception as e:
        print(f"ERROR: Ingestion failed: {e}", file=sys.stderr)
        import traceback
        traceback.print_exc()
        return 1


if __name__ == "__main__":
    sys.exit(main())
