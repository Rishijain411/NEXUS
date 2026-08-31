"""NEXUS Logical Agent Implementations.

Each specialized agent is a deterministic class operating under strict tool allowlists.
"""

from __future__ import annotations

import logging
from typing import Any

from pydantic import BaseModel, Field

from nexus.agents.base import BaseAgent, FactualClaim, ClaimEvidence
from nexus.agents.tools.models import ToolCallRecord, ToolResult
from nexus.agents.tools.registry import call_tool
from nexus.rag.retriever import get_evidence_retriever

logger = logging.getLogger(__name__)


# ── Agent Inputs & Outputs ──────────────────────────────────────────

class InvestigationInput(BaseModel):
    plant_id: str
    question: str
    lookback_days: int = 14


class MonitoringInput(BaseModel):
    threshold_risk: float = 0.40


class ScenarioInput(BaseModel):
    disruption_params: dict[str, Any]


class EvidenceInput(BaseModel):
    query: str
    top_k: int = 5


# ── 1. MonitoringAgent ──────────────────────────────────────────────

class MonitoringAgent(BaseAgent):
    """Scans all plants and flags assets where risk exceeds alert threshold."""

    def __init__(self) -> None:
        super().__init__(
            name="MonitoringAgent",
            allowed_tools=["get_asset_risk", "get_inventory", "get_weather", "get_transport_status"],
        )

    def run(self, input_data: MonitoringInput, context: dict[str, Any]) -> dict[str, Any]:
        from pipelines.ingestion.fixtures.generator import FIXTURE_PLANTS
        alerts = []
        for p in FIXTURE_PLANTS[:10]:
            pid = p["id"]
            risk_res = call_tool("get_asset_risk", plant_id=pid)
            context.get("tool_calls", []).append(risk_res)
            prob = risk_res.result.get("risk_probability", 0.0)
            if prob >= input_data.threshold_risk:
                alerts.append({
                    "plant_id": pid,
                    "name": p["name"],
                    "risk_probability": prob,
                    "risk_class": risk_res.result.get("risk_class"),
                    "tool_call_id": risk_res.tool_call_id,
                })
        return {"alerts_count": len(alerts), "alerts": alerts}


# ── 2. InvestigationAgent ───────────────────────────────────────────

class InvestigationAgent(BaseAgent):
    """Gathers diagnostic evidence for a specific plant risk inquiry."""

    def __init__(self) -> None:
        super().__init__(
            name="InvestigationAgent",
            allowed_tools=[
                "get_asset",
                "get_asset_risk",
                "get_inventory",
                "get_weather",
                "get_transport_status",
                "get_dependency_graph",
                "get_prediction_provenance",
                "search_evidence",
            ],
        )

    def run(self, input_data: InvestigationInput, context: dict[str, Any]) -> dict[str, Any]:
        pid = input_data.plant_id
        tool_records = context.setdefault("tool_calls", [])

        # 1. Fetch asset details
        asset_res = call_tool("get_asset", plant_id=pid)
        tool_records.append(asset_res)
        if "error" in asset_res.result:
            return {"error": asset_res.result["error"], "plant_id": pid}

        # 2. Fetch risk assessment
        risk_res = call_tool("get_asset_risk", plant_id=pid)
        tool_records.append(risk_res)

        # 3. Fetch fuel inventory
        inv_res = call_tool("get_inventory", plant_id=pid, days_back=input_data.lookback_days)
        tool_records.append(inv_res)

        # 4. Fetch weather history
        wx_res = call_tool("get_weather", plant_id=pid, days_back=7)
        tool_records.append(wx_res)

        # 5. Fetch transport status
        trans_res = call_tool("get_transport_status", plant_id=pid)
        tool_records.append(trans_res)

        # 6. Fetch dependency graph
        dep_res = call_tool("get_dependency_graph", node_id=pid, depth=2)
        tool_records.append(dep_res)

        # 7. Fetch prediction provenance
        prov_res = call_tool("get_prediction_provenance", plant_id=pid)
        tool_records.append(prov_res)

        return {
            "asset": asset_res,
            "risk": risk_res,
            "inventory": inv_res,
            "weather": wx_res,
            "transport": trans_res,
            "dependencies": dep_res,
            "provenance": prov_res,
        }


# ── 3. ScenarioAgent ────────────────────────────────────────────────

class ScenarioAgent(BaseAgent):
    """Simulates cascading impacts of disruption hypotheses."""

    def __init__(self) -> None:
        super().__init__(
            name="ScenarioAgent",
            allowed_tools=["run_cascade_scenario", "run_power_simulation", "get_dependency_graph"],
        )

    def run(self, input_data: ScenarioInput, context: dict[str, Any]) -> dict[str, Any]:
        tool_records = context.setdefault("tool_calls", [])
        cascade_res = call_tool("run_cascade_scenario", disruption_params=input_data.disruption_params)
        tool_records.append(cascade_res)
        return {"cascade": cascade_res}


# ── 4. EvidenceAgent ────────────────────────────────────────────────

class EvidenceAgent(BaseAgent):
    """Searches regulatory document chunks matching the query context."""

    def __init__(self) -> None:
        super().__init__(
            name="EvidenceAgent",
            allowed_tools=["search_evidence", "get_model_metadata"],
        )

    def run(self, input_data: EvidenceInput, context: dict[str, Any]) -> list[Any]:
        retriever = get_evidence_retriever()
        chunks = retriever.search(query=input_data.query, top_k=input_data.top_k)
        context.setdefault("retrieved_documents", []).extend(chunks)
        return chunks


# ── 5. RiskExplanationAgent ─────────────────────────────────────────

class RiskExplanationAgent(BaseAgent):
    """Synthesizes structured findings into grounded factual claims."""

    def __init__(self) -> None:
        super().__init__(
            name="RiskExplanationAgent",
            allowed_tools=["get_asset", "get_asset_risk", "get_inventory", "get_weather", "get_transport_status", "search_evidence"],
        )

    def run(self, input_data: BaseModel, context: dict[str, Any]) -> list[FactualClaim]:
        diag = context.get("investigation_data", {})
        evidence_chunks = context.get("retrieved_documents", [])
        claims: list[FactualClaim] = []

        asset_res: ToolResult = diag.get("asset")
        risk_res: ToolResult = diag.get("risk")
        inv_res: ToolResult = diag.get("inventory")
        wx_res: ToolResult = diag.get("weather")
        trans_res: ToolResult = diag.get("transport")
        dep_res: ToolResult = diag.get("dependencies")

        if not asset_res or "error" in asset_res.result:
            return claims

        # Claim 1: Plant identification & Capacity
        p_name = asset_res.result.get("name", "")
        p_cap = asset_res.result.get("installed_capacity_mw", 0)
        p_state = asset_res.result.get("state", "")
        claims.append(
            FactualClaim(
                claim=f"{p_name} is a {p_cap:,.0f} MW thermal power generating station located in {p_state}.",
                claim_type="FACTUAL",
                evidence=[ClaimEvidence(type="tool_call", tool_call_id=asset_res.tool_call_id)],
            )
        )

        # Claim 2: Current Risk Probability
        prob = risk_res.result.get("risk_probability", 0.0)
        r_class = risk_res.result.get("risk_class", "MEDIUM")
        p_low = risk_res.result.get("prediction_interval_lower", 0.0)
        p_high = risk_res.result.get("prediction_interval_upper", 0.0)
        claims.append(
            FactualClaim(
                claim=f"The estimated 14-day outage risk probability is {prob:.1%} [{p_low:.1%} - {p_high:.1%}], categorized as {r_class} risk.",
                claim_type="FACTUAL",
                evidence=[ClaimEvidence(type="tool_call", tool_call_id=risk_res.tool_call_id)],
            )
        )

        # Claim 3: Coal Inventory Level
        stock_days = inv_res.result.get("current_stock_days", 20.0)
        is_crit = inv_res.result.get("is_critical", False)
        crit_str = "CRITICAL (below 7-day CEA norm)" if is_crit else "adequate"
        claims.append(
            FactualClaim(
                claim=f"Current on-site coal fuel inventory is {stock_days:.1f} days, which is {crit_str}.",
                claim_type="FACTUAL",
                evidence=[ClaimEvidence(type="tool_call", tool_call_id=inv_res.tool_call_id)],
            )
        )

        # Claim 4: Weather observation
        rain = wx_res.result.get("total_rainfall_mm", 0.0)
        claims.append(
            FactualClaim(
                claim=f"Regional weather telemetry recorded {rain:.1f} mm of total cumulative rainfall over the past 7 days.",
                claim_type="FACTUAL",
                evidence=[ClaimEvidence(type="tool_call", tool_call_id=wx_res.tool_call_id)],
            )
        )

        # Claim 5: Transport Corridor Disruption
        corridor_dis = trans_res.result.get("corridor_disrupted", False)
        active_cnt = trans_res.result.get("active_disruptions_count", 0)
        if corridor_dis:
            claims.append(
                FactualClaim(
                    claim=f"Rail freight supply corridor is impacted by {active_cnt} active transit bottleneck event(s).",
                    claim_type="CAUSAL",
                    evidence=[ClaimEvidence(type="tool_call", tool_call_id=trans_res.tool_call_id)],
                )
            )

        # Claim 6: Regulatory Norm Citation (Document Grounded)
        if evidence_chunks:
            top_chunk = evidence_chunks[0]
            claims.append(
                FactualClaim(
                    claim=f"Under {top_chunk.chunk.publisher} guidelines, power stations must maintain normative stock to absorb transport disruptions.",
                    claim_type="PROCEDURAL",
                    evidence=[ClaimEvidence(type="document", chunk_id=top_chunk.chunk_id)],
                )
            )

        return claims


# ── 6. DecisionSynthesisAgent ───────────────────────────────────────

class DecisionSynthesisAgent(BaseAgent):
    """Combines all agent outputs into final decision support report."""

    def __init__(self) -> None:
        super().__init__(
            name="DecisionSynthesisAgent",
            allowed_tools=[
                "get_asset", "get_asset_risk", "get_inventory", "get_weather",
                "get_transport_status", "get_dependency_graph", "search_evidence",
                "get_model_metadata", "get_data_quality", "get_prediction_provenance",
            ],
        )

    def run(self, input_data: BaseModel, context: dict[str, Any]) -> Any:
        pass
