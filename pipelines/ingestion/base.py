"""NEXUS Ingestion Pipeline — Base Abstractions.

Defines the SourceAdapter ABC, StorageAdapter, DataContract, and ValidationReport.
All ingestion must implement these interfaces for idempotency and traceability.
"""

from __future__ import annotations

import hashlib
import json
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from pydantic import BaseModel


# ─────────────────────────────────────────────────────────────────
# Data Contract
# ─────────────────────────────────────────────────────────────────

@dataclass(frozen=True)
class FieldSpec:
    """Specification for a single field in a data contract."""

    name: str
    dtype: str  # python type name: 'str', 'float', 'int', 'datetime'
    required: bool = True
    nullable: bool = False
    description: str = ""
    units: str | None = None
    min_value: float | None = None
    max_value: float | None = None


@dataclass(frozen=True)
class DataContract:
    """Machine-readable data contract for an external source.

    Every external source must have a DataContract before its adapter is implemented.
    See DATA_CONTRACTS.md for the human-readable version.
    """

    source_name: str
    source_type: str
    url: str | None
    update_cadence_hours: int | None
    fields: tuple[FieldSpec, ...]
    timestamp_field: str
    geographic_fields: tuple[str, ...] = ()
    description: str = ""
    version: str = "1.0.0"

    def field_names(self) -> set[str]:
        return {f.name for f in self.fields}

    def required_fields(self) -> set[str]:
        return {f.name for f in self.fields if f.required}


# ─────────────────────────────────────────────────────────────────
# Validation Report
# ─────────────────────────────────────────────────────────────────

@dataclass
class FieldValidationError:
    """A single field-level validation failure."""

    record_index: int
    field_name: str
    error_type: str  # MISSING, OUTLIER, SCHEMA_VIOLATION, etc.
    value: Any
    message: str


@dataclass
class ValidationReport:
    """Result of validating a batch of records against a DataContract.

    Machine-readable. Serializable to JSON for outputs/data_quality_report.json.
    """

    source_name: str
    validated_at: datetime
    total_records: int
    valid_records: int
    invalid_records: int
    field_errors: list[FieldValidationError] = field(default_factory=list)
    schema_version: str = "1.0.0"
    data_mode: str = "fixture"  # INV-003: always present

    @property
    def pass_rate(self) -> float:
        if self.total_records == 0:
            return 1.0
        return self.valid_records / self.total_records

    def to_dict(self) -> dict[str, Any]:
        return {
            "source_name": self.source_name,
            "validated_at": self.validated_at.isoformat(),
            "total_records": self.total_records,
            "valid_records": self.valid_records,
            "invalid_records": self.invalid_records,
            "pass_rate": round(self.pass_rate, 4),
            "field_error_count": len(self.field_errors),
            "field_errors": [
                {
                    "record_index": e.record_index,
                    "field": e.field_name,
                    "error_type": e.error_type,
                    "value": str(e.value),
                    "message": e.message,
                }
                for e in self.field_errors[:50]  # Cap at 50 for report size
            ],
            "schema_version": self.schema_version,
            "data_mode": self.data_mode,
        }

    def to_json(self) -> str:
        return json.dumps(self.to_dict(), indent=2)


# ─────────────────────────────────────────────────────────────────
# Watermark (Idempotency)
# ─────────────────────────────────────────────────────────────────

def compute_record_hash(source_name: str, source_id: str, observed_at: str) -> str:
    """Compute a deterministic hash for idempotency checking.

    Uses SHA-256 of (source_name, source_id, observed_at).
    Records already ingested with this hash are skipped.

    INV: Running ingestion twice on the same input MUST NOT create duplicate records.
    """
    payload = f"{source_name}|{source_id}|{observed_at}"
    return hashlib.sha256(payload.encode()).hexdigest()


class WatermarkStore:
    """In-memory (Phase 1) watermark store for idempotency.

    Tracks which (source_name, source_id, observed_at) tuples have been ingested.
    Phase 2: replace with PostgreSQL-backed store.
    """

    def __init__(self) -> None:
        self._seen: set[str] = set()

    def is_ingested(self, source_name: str, source_id: str, observed_at: str) -> bool:
        """Return True if this record has already been ingested."""
        h = compute_record_hash(source_name, source_id, observed_at)
        return h in self._seen

    def mark_ingested(self, source_name: str, source_id: str, observed_at: str) -> None:
        """Mark a record as ingested."""
        h = compute_record_hash(source_name, source_id, observed_at)
        self._seen.add(h)

    def __len__(self) -> int:
        return len(self._seen)


# ─────────────────────────────────────────────────────────────────
# Source Adapter ABC
# ─────────────────────────────────────────────────────────────────

class SourceAdapter(ABC):
    """Abstract base class for all external data source adapters.

    Each source (CEA coal, weather, plant registry) implements this interface.
    All adapters must support fixture mode (DATA_MODE=fixture).
    """

    source_name: str
    data_contract: DataContract

    @abstractmethod
    def fetch(
        self, start: datetime, end: datetime
    ) -> list[dict[str, Any]]:
        """Fetch raw records from the source for the given time range.

        Args:
            start: UTC start of the desired time range (inclusive)
            end: UTC end of the desired time range (exclusive)

        Returns:
            List of raw record dicts (schema matches DataContract.fields)
        """
        ...

    @abstractmethod
    def validate(self, records: list[dict[str, Any]]) -> ValidationReport:
        """Validate records against the DataContract.

        Args:
            records: Raw records from fetch()

        Returns:
            ValidationReport with pass/fail counts and field errors
        """
        ...

    @abstractmethod
    def to_domain(self, records: list[dict[str, Any]]) -> list[BaseModel]:
        """Convert validated raw records to domain model instances.

        Args:
            records: Validated raw records (passed validation in validate())

        Returns:
            List of domain model instances
        """
        ...

    def _validate_field(
        self,
        record: dict[str, Any],
        spec: FieldSpec,
        record_index: int,
    ) -> list[FieldValidationError]:
        """Validate a single field in a record against its FieldSpec."""
        errors: list[FieldValidationError] = []
        value = record.get(spec.name)

        # Required field check
        if spec.required and not spec.nullable and value is None:
            errors.append(FieldValidationError(
                record_index=record_index,
                field_name=spec.name,
                error_type="MISSING",
                value=None,
                message=f"Required field '{spec.name}' is missing or null",
            ))
            return errors

        if value is None:
            return errors  # Nullable field, None is OK

        # Range checks for numeric fields
        if spec.min_value is not None and isinstance(value, (int, float)):
            if value < spec.min_value:
                errors.append(FieldValidationError(
                    record_index=record_index,
                    field_name=spec.name,
                    error_type="OUTLIER",
                    value=value,
                    message=f"'{spec.name}' value {value} < minimum {spec.min_value}",
                ))
        if spec.max_value is not None and isinstance(value, (int, float)):
            if value > spec.max_value:
                errors.append(FieldValidationError(
                    record_index=record_index,
                    field_name=spec.name,
                    error_type="OUTLIER",
                    value=value,
                    message=f"'{spec.name}' value {value} > maximum {spec.max_value}",
                ))

        return errors

    def _run_contract_validation(
        self, records: list[dict[str, Any]], data_mode: str = "fixture"
    ) -> ValidationReport:
        """Run full DataContract validation on a list of records."""
        field_errors: list[FieldValidationError] = []
        valid_count = 0

        for i, record in enumerate(records):
            record_errors: list[FieldValidationError] = []
            for spec in self.data_contract.fields:
                record_errors.extend(self._validate_field(record, spec, i))
            if record_errors:
                field_errors.extend(record_errors)
            else:
                valid_count += 1

        return ValidationReport(
            source_name=self.source_name,
            validated_at=datetime.now(tz=timezone.utc),
            total_records=len(records),
            valid_records=valid_count,
            invalid_records=len(records) - valid_count,
            field_errors=field_errors,
            data_mode=data_mode,
        )


# ─────────────────────────────────────────────────────────────────
# Storage Adapter
# ─────────────────────────────────────────────────────────────────

class StorageAdapter:
    """Writes ingested data to Bronze / Silver layers as Parquet files.

    Bronze: raw records as received, partitioned by source + date.
    Silver: validated, schema-normalized records.
    Gold: analytics-ready entities in PostgreSQL (Phase 1: CSV/Parquet).
    """

    def __init__(self, base_path: Path) -> None:
        self.base_path = base_path

    def write_bronze(
        self,
        records: list[dict[str, Any]],
        source_name: str,
        partition_date: str,
    ) -> Path:
        """Write raw records to Bronze layer.

        Path: {base_path}/bronze/{source_name}/{partition_date}/data.json
        Files are immutable once written (Bronze is append-only by date partition).
        """
        import json as json_mod

        output_dir = self.base_path / "bronze" / source_name / partition_date
        output_dir.mkdir(parents=True, exist_ok=True)
        output_path = output_dir / "data.json"

        # Bronze is immutable — don't overwrite if already exists (idempotency)
        if output_path.exists():
            return output_path

        with output_path.open("w", encoding="utf-8") as f:
            json_mod.dump(records, f, indent=2, default=str)

        return output_path

    def write_silver(
        self,
        records: list[dict[str, Any]],
        entity_name: str,
        partition_date: str,
    ) -> Path:
        """Write normalized records to Silver layer."""
        import json as json_mod

        output_dir = self.base_path / "silver" / entity_name / partition_date
        output_dir.mkdir(parents=True, exist_ok=True)
        output_path = output_dir / "data.json"

        with output_path.open("w", encoding="utf-8") as f:
            json_mod.dump(records, f, indent=2, default=str)

        return output_path
