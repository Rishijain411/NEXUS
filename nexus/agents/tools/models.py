"""NEXUS Tool Layer Domain Models.

Every deterministic tool executed by the system returns a ToolResult envelope.
INV-002: System generates unique tool_call_id for verifiable evidence tracing.
INV-003: is_synthetic_data is strictly tracked.
INV-004: called_at is guaranteed UTC.
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator


class ToolResult(BaseModel):
    """Uniform result envelope returned by all NEXUS tools."""

    model_config = ConfigDict(populate_by_name=True)

    tool_call_id: str = Field(
        default_factory=lambda: f"tool_{uuid.uuid4().hex[:12]}",
        description="System-generated unique identifier for evidence tracing (INV-002)",
    )
    tool_name: str = Field(description="Name of the executed tool")
    tool_version: str = Field(default="1.0.0", description="Semantic version of tool implementation")
    called_at: datetime = Field(
        default_factory=lambda: datetime.now(tz=timezone.utc),
        description="UTC timestamp of invocation (INV-004)",
    )
    input_params: dict[str, Any] = Field(
        default_factory=dict,
        description="Parameters passed to the tool",
    )
    result: dict[str, Any] = Field(
        default_factory=dict,
        description="Structured payload returned by the tool",
    )
    data_freshness_hours: float | None = Field(
        default=None,
        description="Hours since latest source observation in result payload",
    )
    is_synthetic_data: bool = Field(
        default=True,
        description="Must be true if backing data is synthetic fixture (INV-003)",
    )
    warnings: list[str] = Field(
        default_factory=list,
        description="Operational warnings, freshness notices, or constraint caveats",
    )

    @field_validator("called_at")
    @classmethod
    def must_be_utc(cls, v: datetime) -> datetime:
        if v.tzinfo is None:
            raise ValueError("called_at must be UTC-aware. INV-004.")
        return v


class ToolCallRecord(BaseModel):
    """Audit log entry of an executed tool call within an agent run."""

    tool_call_id: str
    tool_name: str
    input_params: dict[str, Any]
    result_summary: str
    called_at: datetime
    latency_ms: int
    success: bool
    error_message: str | None = None
    is_synthetic_data: bool = True
    raw_result: dict[str, Any] = Field(default_factory=dict)
