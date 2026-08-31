"""NEXUS Agents Tools Package."""

from nexus.agents.tools.models import ToolCallRecord, ToolResult
from nexus.agents.tools.registry import (
    TOOL_REGISTRY,
    call_tool,
    get_asset,
    get_asset_risk,
    get_data_quality,
    get_dependency_graph,
    get_inventory,
    get_model_metadata,
    get_prediction_provenance,
    get_transport_status,
    get_weather,
    run_cascade_scenario,
    run_power_simulation,
    search_evidence,
)

__all__ = [
    "ToolResult",
    "ToolCallRecord",
    "TOOL_REGISTRY",
    "call_tool",
    "get_asset",
    "get_asset_risk",
    "get_weather",
    "get_inventory",
    "get_transport_status",
    "get_dependency_graph",
    "run_cascade_scenario",
    "run_power_simulation",
    "search_evidence",
    "get_model_metadata",
    "get_data_quality",
    "get_prediction_provenance",
]
