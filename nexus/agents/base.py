"""NEXUS Agent Base Classes and Domain Schemas.

Defines:
- BaseAgent abstract class with tool allowlist enforcement
- AgentRun audit container logging every tool call, chunk citation, and claim
- AgentReport structured response schema
"""

from __future__ import annotations

import time
import uuid
from abc import ABC, abstractmethod
from datetime import datetime, timezone
from typing import Any, Type

from pydantic import BaseModel, ConfigDict, Field, field_validator

from nexus.agents.tools.models import ToolCallRecord, ToolResult
from nexus.rag.models import EvidenceChunk


class ClaimEvidence(BaseModel):
    """Link from a claim to a verified evidence object (tool_call or document chunk)."""

    type: str = Field(description="'tool_call' or 'document'")
    tool_call_id: str | None = None
    chunk_id: str | None = None


class FactualClaim(BaseModel):
    """An individual atomic claim with associated evidence references."""

    claim: str
    claim_type: str = Field(default="FACTUAL", description="FACTUAL, CAUSAL, PROCEDURAL, UNCERTAIN")
    evidence: list[ClaimEvidence] = Field(default_factory=list)
    status: str = Field(default="SUPPORTED", description="SUPPORTED or UNSUPPORTED")


class AgentReport(BaseModel):
    """Structured decision support report synthesized by the agent orchestrator."""

    report_id: str = Field(default_factory=lambda: f"rep_{uuid.uuid4().hex[:12]}")
    plant_id: str
    plant_name: str
    question: str
    summary: str
    risk_level_before: float
    risk_level_after: float
    risk_class: str
    feature_changes: list[dict[str, Any]] = Field(default_factory=list)
    affected_dependencies: list[dict[str, Any]] = Field(default_factory=list)
    cited_evidence: list[dict[str, Any]] = Field(default_factory=list)
    claims: list[FactualClaim] = Field(default_factory=list)
    uncertainty_statement: str
    recommended_action: str
    is_synthetic_data: bool = True
    created_at: datetime = Field(default_factory=lambda: datetime.now(tz=timezone.utc))


class AgentRun(BaseModel):
    """Complete traceable record of an agent orchestration run."""

    model_config = ConfigDict(populate_by_name=True, protected_namespaces=())

    run_id: str = Field(default_factory=lambda: f"run_{uuid.uuid4().hex[:12]}")
    plant_id: str
    question: str
    agents_invoked: list[str] = Field(default_factory=list)
    tool_calls: list[ToolCallRecord] = Field(default_factory=list)
    retrieved_documents: list[EvidenceChunk] = Field(default_factory=list)
    final_report: AgentReport
    latency_ms: int = 0
    total_tokens: int = 0
    model_version: str = "nexus-agent-v3.0"
    hallucination_flags: list[str] = Field(default_factory=list)
    evidence_coverage_rate: float = 1.0
    unsupported_claim_rate: float = 0.0
    created_at: datetime = Field(default_factory=lambda: datetime.now(tz=timezone.utc))

    @field_validator("created_at")
    @classmethod
    def must_be_utc(cls, v: datetime) -> datetime:
        if v.tzinfo is None:
            raise ValueError("created_at must be UTC-aware. INV-004.")
        return v


class BaseAgent(ABC):
    """Abstract base class for all specialized NEXUS logical agents."""

    def __init__(
        self,
        name: str,
        allowed_tools: list[str],
        timeout_seconds: int = 30,
        max_retries: int = 2,
    ) -> None:
        self.name = name
        self.allowed_tools = set(allowed_tools)
        self.timeout_seconds = timeout_seconds
        self.max_retries = max_retries

    def check_tool_permission(self, tool_name: str) -> None:
        """Enforce strict tool allowlist permissions."""
        if tool_name not in self.allowed_tools:
            raise PermissionError(
                f"Agent '{self.name}' is not permitted to invoke tool '{tool_name}'. "
                f"Allowed tools: {sorted(list(self.allowed_tools))}"
            )

    @abstractmethod
    def run(self, input_data: BaseModel, context: dict[str, Any]) -> Any:
        """Execute agent logic given input data and execution context."""
