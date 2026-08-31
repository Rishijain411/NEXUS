"""NEXUS Agents Package."""

from nexus.agents.base import AgentReport, AgentRun, BaseAgent, ClaimEvidence, FactualClaim
from nexus.agents.logical import (
    DecisionSynthesisAgent,
    EvidenceAgent,
    EvidenceInput,
    InvestigationAgent,
    InvestigationInput,
    MonitoringAgent,
    MonitoringInput,
    RiskExplanationAgent,
    ScenarioAgent,
    ScenarioInput,
)
from nexus.agents.orchestrator import AgentOrchestrator, get_agent_orchestrator

__all__ = [
    "BaseAgent",
    "FactualClaim",
    "ClaimEvidence",
    "AgentReport",
    "AgentRun",
    "MonitoringAgent",
    "InvestigationAgent",
    "ScenarioAgent",
    "EvidenceAgent",
    "RiskExplanationAgent",
    "DecisionSynthesisAgent",
    "AgentOrchestrator",
    "get_agent_orchestrator",
]
