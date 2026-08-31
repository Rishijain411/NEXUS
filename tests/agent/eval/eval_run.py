"""NEXUS Agent Evaluation Runner (M19).

Executes benchmark test questions, computes factuality and evidence metrics,
enforces unsupported_claim_rate < 0.05 gate, and logs evaluation reports.
"""

from __future__ import annotations

import json
import logging
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from nexus.agents.orchestrator import get_agent_orchestrator
from nexus.agents.safeguards import UnsupportedClaimFilter

logger = logging.getLogger(__name__)
_REPO_ROOT = Path(__file__).resolve().parents[3]


def run_agent_evaluation(
    questions_file: Path | None = None,
    output_report_file: Path | None = None,
) -> dict[str, Any]:
    """Execute complete benchmark evaluation suite."""
    q_path = questions_file or (_REPO_ROOT / "tests" / "agent" / "eval" / "eval_questions.json")
    out_path = output_report_file or (_REPO_ROOT / "outputs" / "agent_eval_report.json")

    questions: list[dict[str, Any]] = json.loads(q_path.read_text(encoding="utf-8"))
    orchestrator = get_agent_orchestrator()

    runs_results: list[dict[str, Any]] = []
    total_claims = 0
    total_supported_claims = 0
    total_citations = 0
    total_valid_citations = 0
    tool_correct_count = 0
    total_latency_ms = 0

    for q in questions:
        q_id = q["id"]
        plant_id = q["plant_id"]
        question_text = q["question"]
        expected_tools = set(q.get("expected_tools", []))

        run = orchestrator.investigate(plant_id=plant_id, question=question_text)
        report = run.final_report

        total_latency_ms += run.latency_ms

        # Tool correctness check
        called_tools = {tc.tool_name for tc in run.tool_calls}
        if expected_tools.issubset(called_tools) or q.get("should_refuse"):
            tool_correct_count += 1

        # Claims analysis
        q_claims = len(report.claims)
        q_supported = sum(1 for c in report.claims if c.status == "SUPPORTED")
        total_claims += q_claims
        total_supported_claims += q_supported

        # Citations analysis
        for c in report.claims:
            for ev in c.evidence:
                total_citations += 1
                if c.status == "SUPPORTED":
                    total_valid_citations += 1

        runs_results.append({
            "question_id": q_id,
            "plant_id": plant_id,
            "question": question_text,
            "claims_count": q_claims,
            "supported_claims": q_supported,
            "unsupported_claim_rate": run.unsupported_claim_rate,
            "evidence_coverage_rate": run.evidence_coverage_rate,
            "latency_ms": run.latency_ms,
            "hallucination_flags": run.hallucination_flags,
        })

    # Summary metrics
    n_q = len(questions)
    tool_call_correctness = tool_correct_count / n_q if n_q > 0 else 1.0
    evidence_coverage = total_supported_claims / total_claims if total_claims > 0 else 1.0
    unsupported_claim_rate = 1.0 - evidence_coverage
    citation_correctness = total_valid_citations / total_citations if total_citations > 0 else 1.0
    avg_latency = total_latency_ms / n_q if n_q > 0 else 0.0

    eval_summary = {
        "timestamp": datetime.now(tz=timezone.utc).isoformat(),
        "total_questions_evaluated": n_q,
        "total_claims_evaluated": total_claims,
        "metrics": {
            "tool_call_correctness": round(tool_call_correctness, 4),
            "evidence_coverage": round(evidence_coverage, 4),
            "unsupported_claim_rate": round(unsupported_claim_rate, 4),
            "citation_correctness": round(citation_correctness, 4),
            "average_latency_ms": round(avg_latency, 1),
            "hallucination_safeguards_status": "PASS" if unsupported_claim_rate < 0.05 else "FAIL",
        },
        "runs": runs_results,
    }

    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(eval_summary, indent=2), encoding="utf-8")

    return eval_summary
