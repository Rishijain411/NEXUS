"""NEXUS FastAPI Application — Main Entry Point."""

from __future__ import annotations

import json
import os
import pickle
import sys
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

_REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(_REPO_ROOT))

from nexus.domain.enums import RiskClass
from nexus.features.builder import FeatureBuilder
from nexus.features.metadata import FEATURE_NAMES
from pipelines.ingestion.fixtures.generator import FIXTURE_PLANTS
from models.training.baselines import NEXUSLogisticRegression, NaiveBaseline
from nexus.graph.cascade import DisruptionEvent, DisruptionType
from nexus.graph.fixtures import build_fixture_graph
from nexus.graph.infrastructure import InfrastructureGraph
from nexus.simulation.power import PowerSimulator
from nexus.simulation.scenario import ScenarioDefinition, get_scenario_engine


# ─────────────────────────────────────────────────────────────────
# App Setup
# ─────────────────────────────────────────────────────────────────

DATA_MODE = os.environ.get("DATA_MODE", "fixture")
ALLOWED_ORIGINS = os.environ.get("ALLOWED_ORIGINS", "http://localhost:3000").split(",")

app = FastAPI(
    title="NEXUS Risk API",
    description="NEXUS Critical Infrastructure Resilience OS — Risk Inference API",
    version="0.1.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Lazy-loaded model and builder
_model: Any = None
_builder: FeatureBuilder | None = None
_training_meta: dict[str, Any] = {}
_plant_index: dict[str, dict[str, Any]] = {}


def get_model() -> Any:
    global _model, _training_meta
    if _model is None:
        model_path = _REPO_ROOT / "models" / "artifacts" / "champion_model.pkl"
        meta_path = _REPO_ROOT / "models" / "artifacts" / "training_meta.json"
        if model_path.exists():
            with model_path.open("rb") as f:
                _model = pickle.load(f)  # noqa: S301 — internal artifact
            if meta_path.exists():
                _training_meta = json.loads(meta_path.read_text())
        else:
            _model = None  # Use naive baseline
    return _model


def get_builder() -> FeatureBuilder:
    global _builder
    if _builder is None:
        _builder = FeatureBuilder(data_dir=_REPO_ROOT / "data")
    return _builder


def get_plant_index() -> dict[str, dict[str, Any]]:
    global _plant_index
    if not _plant_index:
        _plant_index = {p["id"]: p for p in FIXTURE_PLANTS}
    return _plant_index


def predict_for_plant(plant_id: str, as_of: datetime) -> dict[str, Any]:
    """Generate a prediction for a single plant."""
    builder = get_builder()
    model = get_model()

    # If running in fixture mode and query date is beyond fixture bounds, use latest fixture snapshot
    effective_as_of = as_of
    if DATA_MODE == "fixture" and as_of.year > 2023:
        effective_as_of = datetime(2023, 12, 1, tzinfo=timezone.utc)

    try:
        row = builder.build(plant_id=plant_id, as_of=effective_as_of)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Feature extraction failed: {e}")

    # Get prediction
    if model is not None:
        import numpy as np
        X = [[row.features.get(fn) or 0.0 for fn in FEATURE_NAMES]]
        X_np = np.array(X)
        if hasattr(model, "_nexus_scaler"):
            X_np = model._nexus_scaler.transform(X_np)  # type: ignore[attr-defined]
        try:
            proba = float(model.predict_proba(X_np)[0][1])
        except Exception:
            proba = 0.3
        model_version = _training_meta.get("run_id", "unknown")[:12]
    else:
        # Naive baseline
        from models.training.train import NaiveBaseline
        baseline = NaiveBaseline()
        X = [[row.features.get(fn) or 0.0 for fn in FEATURE_NAMES]]
        proba = baseline.predict_proba(X, FEATURE_NAMES)[0]
        model_version = "naive-baseline-v0"

    # Classify risk
    if proba >= 0.80:
        risk_class = "CRITICAL"
    elif proba >= 0.60:
        risk_class = "HIGH"
    elif proba >= 0.30:
        risk_class = "MEDIUM"
    else:
        risk_class = "LOW"

    margin = min(proba * 0.15, 0.10)
    lower = max(0.0, proba - margin)
    upper = min(1.0, proba + margin)

    # Top contributing features (by absolute deviation from baseline)
    feature_vals = row.features
    top_factors = []
    for feat_name in ["coal_stock_days", "rainfall_7d_mm", "transport_disruptions_7d",
                       "coal_arrival_7d_avg", "days_since_last_delivery", "rainfall_3d_mm"]:
        val = feature_vals.get(feat_name)
        if val is not None:
            # Direction heuristic: lower coal = higher risk, more rain = higher risk
            if feat_name in ("coal_stock_days", "coal_arrival_7d_avg", "coal_arrival_3d_avg"):
                direction = "decreases_risk" if float(val) > 14.0 else "increases_risk"
                importance = max(0.0, 1.0 - float(val) / 30.0) * 0.5
            else:
                direction = "increases_risk" if float(val) > 0 else "decreases_risk"
                importance = min(float(val) / 100.0, 0.5)

            top_factors.append({
                "feature": feat_name,
                "value": round(float(val), 2),
                "direction": direction,
                "importance": round(importance, 3),
            })

    top_factors.sort(key=lambda f: f["importance"], reverse=True)

    plants = get_plant_index()
    plant = plants.get(plant_id, {})

    return {
        "plant_id": plant_id,
        "plant_name": plant.get("name", plant_id),
        "state": plant.get("state"),
        "latitude": plant.get("latitude"),
        "longitude": plant.get("longitude"),
        "installed_capacity_mw": plant.get("installed_capacity_mw"),
        "prediction_timestamp": as_of.isoformat(),
        "risk_probability": round(proba, 4),
        "prediction_interval_lower": round(lower, 4),
        "prediction_interval_upper": round(upper, 4),
        "risk_class": risk_class,
        "horizon_days": 7,
        "model_version": model_version,
        "feature_version": "features-v0.1.0",
        "data_quality_score": round(row.provenance.data_quality_score, 3),
        "data_freshness_hours": 24.0,
        "top_factors": top_factors[:5],
        "data_mode": DATA_MODE,  # INV-003
        "as_of": as_of.isoformat(),
        "features": {k: (round(v, 3) if v is not None else None) for k, v in row.features.items()},
    }


from fastapi.responses import HTMLResponse
from apps.api.dashboard import DASHBOARD_HTML


@app.get("/", response_class=HTMLResponse)
@app.get("/dashboard", response_class=HTMLResponse)
async def dashboard() -> str:
    """Serve the interactive NEXUS visual risk dashboard."""
    return DASHBOARD_HTML


@app.get("/health")
async def health() -> dict[str, Any]:
    """Health check endpoint. INV-003: data_mode always present. ADR-005: Neo4j status."""
    model = get_model()
    from nexus.graph.neo4j_projector import GraphProjector
    projector = GraphProjector()
    return {
        "status": "ok",
        "data_mode": DATA_MODE,
        "model_loaded": model is not None,
        "graph_backend": projector.get_status()["graph_mode"],
        "neo4j_status": projector.get_status(),
        "timestamp": datetime.now(tz=timezone.utc).isoformat(),
        "version": "0.2.0",
    }


# ─────────────────────────────────────────────────────────────────
# Phase 2 Endpoints: Graph, Cascades, Scenarios, Power
# ─────────────────────────────────────────────────────────────────

_fixture_graph: InfrastructureGraph | None = None
_power_simulator: PowerSimulator | None = None


def get_graph() -> InfrastructureGraph:
    global _fixture_graph
    if _fixture_graph is None:
        _fixture_graph = build_fixture_graph()
    return _fixture_graph


def get_power_simulator() -> PowerSimulator:
    global _power_simulator
    if _power_simulator is None:
        _power_simulator = PowerSimulator()
    return _power_simulator


@app.get("/api/v1/graph/topology")
async def get_graph_topology() -> dict[str, Any]:
    """Full infrastructure graph topology (nodes + edges) for frontend visualization."""
    graph = get_graph()
    return {
        **graph.to_dict(),
        "data_mode": DATA_MODE,
    }


@app.get("/api/v1/graph/assets/{asset_id}")
async def get_graph_asset(asset_id: str) -> dict[str, Any]:
    """Inspect a specific graph asset node."""
    graph = get_graph()
    node = graph.get_node(asset_id)
    if not node:
        raise HTTPException(status_code=404, detail=f"Graph asset '{asset_id}' not found.")
    return {
        **node,
        "data_mode": DATA_MODE,
    }


@app.get("/api/v1/graph/dependencies/{asset_id}")
async def get_graph_dependencies(
    asset_id: str,
    depth: int = Query(default=2, ge=1, le=5),
) -> dict[str, Any]:
    """Get subgraph of upstream suppliers and downstream dependents for an asset."""
    graph = get_graph()
    try:
        subgraph = graph.get_dependencies(asset_id, depth=depth)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    return {
        "asset_id": asset_id,
        "depth": depth,
        **subgraph,
        "data_mode": DATA_MODE,
    }


class CreateScenarioRequest(BaseModel):
    name: str = Field(min_length=1, example="Singrauli Flood 4-Day Outage")
    description: str = Field(default="", example="Simulated coal supply reduction due to seasonal flooding")
    disruptions: list[dict[str, Any]] = Field(
        min_length=1,
        example=[
            {
                "node_id": "ce35c5d9-7171-55f4-953d-b70c74f1296f",
                "disruption_type": "SUPPLY_REDUCTION",
                "magnitude": 0.8,
                "duration_days": 4.0,
            }
        ],
    )
    simulation_days: int = Field(default=14, ge=1, le=60)
    comparison_baseline: bool = Field(default=True)


@app.post("/api/v1/scenarios")
async def create_scenario(request: CreateScenarioRequest) -> dict[str, Any]:
    """Create and run a cascading scenario simulation."""
    engine = get_scenario_engine()

    disruptions: list[DisruptionEvent] = []
    for d in request.disruptions:
        disruptions.append(
            DisruptionEvent(
                node_id=uuid.UUID(str(d["node_id"])),
                disruption_type=DisruptionType(d.get("disruption_type", "SUPPLY_REDUCTION")),
                magnitude=float(d.get("magnitude", 0.8)),
                duration_days=float(d.get("duration_days", 4.0)),
                uncertainty=float(d.get("uncertainty", 0.1)),
                start_time=datetime.now(tz=timezone.utc),
            )
        )

    scenario_def = ScenarioDefinition(
        name=request.name,
        description=request.description,
        disruptions=disruptions,
        simulation_days=request.simulation_days,
        comparison_baseline=request.comparison_baseline,
    )

    try:
        result = engine.run_scenario(scenario_def)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Scenario execution failed: {e}")

    return {
        **result.model_dump(mode="json"),
        "data_mode": DATA_MODE,
    }


@app.get("/api/v1/scenarios")
async def list_scenarios() -> dict[str, Any]:
    """List all executed scenarios."""
    engine = get_scenario_engine()
    return {
        "scenarios": engine.list_scenarios(),
        "data_mode": DATA_MODE,
    }


@app.get("/api/v1/scenarios/{scenario_id}")
async def get_scenario_result(scenario_id: str) -> dict[str, Any]:
    """Retrieve full scenario result by ID."""
    engine = get_scenario_engine()
    try:
        scen_uuid = uuid.UUID(scenario_id)
    except ValueError:
        raise HTTPException(status_code=422, detail="Invalid scenario UUID.")

    result = engine.get_scenario(scen_uuid)
    if not result:
        raise HTTPException(status_code=404, detail=f"Scenario '{scenario_id}' not found.")
    return {
        **result.model_dump(mode="json"),
        "data_mode": DATA_MODE,
    }


@app.get("/api/v1/scenarios/{scenario_id}/impact")
async def get_scenario_impact(scenario_id: str) -> dict[str, Any]:
    """Retrieve high-level impact summary for a scenario."""
    engine = get_scenario_engine()
    try:
        scen_uuid = uuid.UUID(scenario_id)
    except ValueError:
        raise HTTPException(status_code=422, detail="Invalid scenario UUID.")

    result = engine.get_scenario(scen_uuid)
    if not result:
        raise HTTPException(status_code=404, detail=f"Scenario '{scenario_id}' not found.")
    return {
        "scenario_id": scenario_id,
        "name": result.definition.name,
        "summary": result.summary_statistics.model_dump(mode="json"),
        "model_assumptions": result.model_assumptions,
        "data_mode": DATA_MODE,
    }


@app.get("/api/v1/cascades/{scenario_id}")
async def get_scenario_cascade(scenario_id: str) -> dict[str, Any]:
    """Retrieve cascade propagation graph for a scenario."""
    engine = get_scenario_engine()
    try:
        scen_uuid = uuid.UUID(scenario_id)
    except ValueError:
        raise HTTPException(status_code=422, detail="Invalid scenario UUID.")

    result = engine.get_scenario(scen_uuid)
    if not result:
        raise HTTPException(status_code=404, detail=f"Scenario '{scenario_id}' not found.")
    return {
        "scenario_id": scenario_id,
        "cascade_result": result.cascade_result.model_dump(mode="json"),
        "data_mode": DATA_MODE,
    }


class PowerSimulationRequest(BaseModel):
    generation_changes: dict[str, float] = Field(
        default={"plant-0000": 0.8},
        example={"plant-0000": 0.8},
        description="Map of plant ID to fraction of capacity lost (0.0 to 1.0)",
    )
    demand_mw: float | None = Field(default=None, example=26500.0)
    available_alternatives: list[str] | None = Field(default=None, example=["plant-0004"])


@app.post("/api/v1/simulation/power")
async def simulate_power(request: PowerSimulationRequest) -> dict[str, Any]:
    """Run simplified multi-region power dispatch simulation. ADR-006."""
    sim = get_power_simulator()
    result = sim.run_power_scenario(
        generation_changes=request.generation_changes,
        demand_mw=request.demand_mw,
        available_alternatives=request.available_alternatives,
    )
    return {
        **result.model_dump(mode="json"),
        "data_mode": DATA_MODE,
    }


@app.get("/api/v1/plants")
async def list_plants(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    state: str | None = Query(default=None),
) -> dict[str, Any]:
    """Paginated list of all plants."""
    plants = list(get_plant_index().values())
    if state:
        plants = [p for p in plants if p.get("state", "").lower() == state.lower()]

    total = len(plants)
    start = (page - 1) * page_size
    end = start + page_size
    page_plants = plants[start:end]

    return {
        "plants": page_plants,
        "total": total,
        "page": page,
        "page_size": page_size,
        "data_mode": DATA_MODE,  # INV-003
    }


@app.get("/api/v1/plants/{plant_id}")
async def get_plant(plant_id: str) -> dict[str, Any]:
    """Plant detail with location."""
    plants = get_plant_index()
    plant = plants.get(plant_id)
    if not plant:
        raise HTTPException(status_code=404, detail=f"Plant '{plant_id}' not found")
    return {**plant, "data_mode": DATA_MODE}


@app.get("/api/v1/plants/{plant_id}/risk")
async def get_plant_risk(plant_id: str) -> dict[str, Any]:
    """Latest risk prediction for a single plant."""
    plants = get_plant_index()
    if plant_id not in plants:
        raise HTTPException(status_code=404, detail=f"Plant '{plant_id}' not found")
    as_of = datetime.now(tz=timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
    return predict_for_plant(plant_id, as_of)


@app.get("/api/v1/risk/top")
async def get_top_risk(
    n: int = Query(default=10, ge=1, le=50, description="Number of top-risk plants to return"),
) -> dict[str, Any]:
    """Top N plants by current risk probability."""
    plants = list(get_plant_index().values())
    as_of = datetime.now(tz=timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)

    predictions = []
    for plant in plants:
        try:
            pred = predict_for_plant(plant["id"], as_of)
            predictions.append(pred)
        except Exception:
            continue

    predictions.sort(key=lambda p: p["risk_probability"], reverse=True)

    return {
        "plants": predictions[:n],
        "total_scored": len(predictions),
        "as_of": as_of.isoformat(),
        "data_mode": DATA_MODE,  # INV-003
    }


class BatchPredictionRequest(BaseModel):
    plant_ids: list[str] = Field(
        default=["plant-0000", "plant-0001", "plant-0004"],
        min_length=1,
        max_length=50,
        description="List of power plant IDs to evaluate",
    )
    as_of: str | None = Field(
        default="2023-12-01T00:00:00Z",
        description="Optional ISO 8601 UTC timestamp (e.g., '2023-12-01T00:00:00Z' or '2023-12-01')",
    )

    model_config = {
        "json_schema_extra": {
            "example": {
                "plant_ids": ["plant-0000", "plant-0001", "plant-0004"],
                "as_of": "2023-12-01T00:00:00Z",
            }
        }
    }


@app.post("/api/v1/predictions/batch")
async def batch_predict(request: BatchPredictionRequest) -> dict[str, Any]:
    """Batch predictions for a list of plant IDs."""
    as_of_dt = datetime.now(tz=timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
    if request.as_of and request.as_of.strip() not in ("", "string", "null", "none"):
        raw = request.as_of.strip()
        try:
            if "T" in raw:
                as_of_dt = datetime.fromisoformat(raw.replace("Z", "+00:00"))
            else:
                as_of_dt = datetime.strptime(raw, "%Y-%m-%d").replace(tzinfo=timezone.utc)
        except (ValueError, TypeError):
            raise HTTPException(
                status_code=422,
                detail=f"Invalid as_of timestamp format: '{request.as_of}'. Expected ISO 8601 (e.g. '2023-12-01T00:00:00Z') or 'YYYY-MM-DD'.",
            )

    plants = get_plant_index()
    results = []
    errors = []
    for plant_id in request.plant_ids:
        # Ignore Swagger placeholder string if mixed in
        if plant_id == "string":
            continue
        if plant_id not in plants:
            errors.append({"plant_id": plant_id, "error": f"Plant '{plant_id}' not found in registry"})
            continue
        try:
            pred = predict_for_plant(plant_id, as_of_dt)
            results.append(pred)
        except Exception as e:
            errors.append({"plant_id": plant_id, "error": str(e)})

    return {
        "predictions": results,
        "errors": errors,
        "as_of": as_of_dt.isoformat(),
        "data_mode": DATA_MODE,
    }


@app.get("/api/v1/predictions/{plant_id}/history")
async def prediction_history(
    plant_id: str,
    days: int = Query(default=30, ge=1, le=365),
) -> dict[str, Any]:
    """Historical predictions for a plant (last N days, weekly sampling)."""
    plants = get_plant_index()
    if plant_id not in plants:
        raise HTTPException(status_code=404, detail=f"Plant '{plant_id}' not found")

    from datetime import timedelta
    history = []
    end = datetime.now(tz=timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
    for i in range(days, 0, -7):
        as_of = end - timedelta(days=i)
        try:
            pred = predict_for_plant(plant_id, as_of)
            history.append({
                "date": as_of.date().isoformat(),
                "risk_probability": pred["risk_probability"],
                "risk_class": pred["risk_class"],
                "coal_stock_days": pred.get("features", {}).get("coal_stock_days"),
            })
        except Exception:
            continue

    return {
        "plant_id": plant_id,
        "history": history,
        "data_mode": DATA_MODE,
    }


@app.get("/api/v1/data-quality")
async def data_quality() -> dict[str, Any]:
    """Machine-readable data quality report."""
    report_path = _REPO_ROOT / "outputs" / "data_quality_report.json"
    if report_path.exists():
        return json.loads(report_path.read_text())
    return {
        "message": "No data quality report found. Run `make validate-data`.",
        "data_mode": DATA_MODE,
        "generated_at": datetime.now(tz=timezone.utc).isoformat(),
    }


@app.get("/api/v1/models")
async def list_models() -> dict[str, Any]:
    """List available model versions."""
    meta_path = _REPO_ROOT / "models" / "artifacts" / "training_meta.json"
    if meta_path.exists():
        meta = json.loads(meta_path.read_text())
        return {
            "models": [
                {
                    "run_id": meta.get("run_id"),
                    "model_type": meta.get("model_type"),
                    "trained_at": meta.get("trained_at"),
                    "data_mode": meta.get("data_mode", DATA_MODE),
                    "test_roc_auc": meta.get("test_metrics", {}).get("roc_auc"),
                    "test_f1": meta.get("test_metrics", {}).get("f1"),
                    "is_champion": True,
                }
            ],
            "data_mode": DATA_MODE,
        }
    return {"models": [], "message": "No trained models found. Run `make train`.", "data_mode": DATA_MODE}


# ─────────────────────────────────────────────────────────────────
# Phase 3 Agent Investigation Endpoints (M20)
# ─────────────────────────────────────────────────────────────────

_agent_runs: dict[str, Any] = {}


class AgentInvestigateRequest(BaseModel):
    plant_id: str
    question: str = "Why did outage risk probability increase?"


class AgentScenarioRequest(BaseModel):
    disruption_params: dict[str, Any]


class AgentExplainRequest(BaseModel):
    plant_id: str


@app.post("/api/v1/agent/investigate")
async def agent_investigate(req: AgentInvestigateRequest) -> dict[str, Any]:
    """Trigger multi-agent root-cause investigation for a plant."""
    from nexus.agents.orchestrator import get_agent_orchestrator
    orchestrator = get_agent_orchestrator()
    run = orchestrator.investigate(plant_id=req.plant_id, question=req.question)
    _agent_runs[run.run_id] = run
    return run.model_dump(mode="json")


@app.post("/api/v1/agent/scenario")
async def agent_scenario(req: AgentScenarioRequest) -> dict[str, Any]:
    """Trigger agent cascade scenario analysis."""
    from nexus.agents.tools.registry import call_tool
    res = call_tool("run_cascade_scenario", disruption_params=req.disruption_params)
    return res.model_dump(mode="json")


@app.post("/api/v1/agent/explain")
async def agent_explain(req: AgentExplainRequest) -> dict[str, Any]:
    """Generate plain-English decision support explanation for a plant."""
    from nexus.agents.orchestrator import get_agent_orchestrator
    orchestrator = get_agent_orchestrator()
    run = orchestrator.investigate(plant_id=req.plant_id, question="Explain risk drivers and status")
    _agent_runs[run.run_id] = run
    return run.final_report.model_dump(mode="json")


@app.get("/api/v1/agent/runs/{run_id}")
async def get_agent_run(run_id: str) -> dict[str, Any]:
    """Retrieve full audit record for a previous agent run."""
    run = _agent_runs.get(run_id)
    if not run:
        raise HTTPException(status_code=404, detail=f"Agent run '{run_id}' not found.")
    return run.model_dump(mode="json")


@app.get("/api/v1/agent/runs/{run_id}/tool-calls")
async def get_agent_run_tool_calls(run_id: str) -> list[dict[str, Any]]:
    """Retrieve all deterministic tool calls executed during an agent run."""
    run = _agent_runs.get(run_id)
    if not run:
        raise HTTPException(status_code=404, detail=f"Agent run '{run_id}' not found.")
    return [tc.model_dump(mode="json") for tc in run.tool_calls]


@app.get("/api/v1/agent/runs/{run_id}/evidence")
async def get_agent_run_evidence(run_id: str) -> list[dict[str, Any]]:
    """Retrieve all cited regulatory and procedure document chunks from an agent run."""
    run = _agent_runs.get(run_id)
    if not run:
        raise HTTPException(status_code=404, detail=f"Agent run '{run_id}' not found.")
    return [doc.model_dump(mode="json") for doc in run.retrieved_documents]

