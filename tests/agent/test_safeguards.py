"""Unit tests for Mechanical Hallucination Safeguards (M19 - INV-002).

Verifies:
- Supported claims pass verification.
- Missing evidence, fake tool_call_id, and fake chunk_id are mechanically rejected.
- Irrelevant evidence or failed tool calls are rejected.
- Unsupported claims are mechanically prefixed with [UNSUPPORTED].
- Agent refuses to invent data when assets do not exist.
- Synthetic data is strictly labeled.
"""

from __future__ import annotations

from datetime import datetime, timezone
import pytest

from nexus.agents.base import AgentReport, ClaimEvidence, FactualClaim
from nexus.agents.orchestrator import get_agent_orchestrator
from nexus.agents.safeguards import CitationVerifier, ClaimExtractor, UnsupportedClaimFilter
from nexus.agents.tools.models import ToolCallRecord
from nexus.rag.models import DocumentChunk, EvidenceChunk


@pytest.fixture
def sample_tool_calls() -> list[ToolCallRecord]:
    return [
        ToolCallRecord(
            tool_call_id="tool_valid_001",
            tool_name="get_inventory",
            input_params={"plant_id": "plant-0000"},
            result_summary="{'current_stock_days': 8.4, 'critical_threshold_days': 7.0}",
            called_at=datetime.now(tz=timezone.utc),
            latency_ms=10,
            success=True,
        ),
        ToolCallRecord(
            tool_call_id="tool_failed_002",
            tool_name="get_weather",
            input_params={"plant_id": "plant-0000"},
            result_summary="{'error': 'Weather station timeout'}",
            called_at=datetime.now(tz=timezone.utc),
            latency_ms=5,
            success=False,
            error_message="Weather station timeout",
        ),
    ]


@pytest.fixture
def sample_evidence_chunks() -> list[EvidenceChunk]:
    chunk = DocumentChunk.create(
        chunk_id="chunk_valid_001",
        document_id="doc_cea_01",
        title="CEA Fuel Stock Guidelines",
        publisher="Central Electricity Authority",
        content="Power plants must maintain minimum normative stock of 15 to 20 days.",
    )
    return [
        EvidenceChunk(
            chunk=chunk,
            similarity_score=0.88,
            retrieval_timestamp=datetime.now(tz=timezone.utc),
        )
    ]


class TestMechanicalSafeguards:
    """Test suite for mechanical citation verifier and claim filters."""

    def test_claim_extractor_classification(self) -> None:
        extractor = ClaimExtractor()
        text = "NTPC Vindhyachal has 4760 MW capacity. Risk increased due to heavy rainfall. Operators must follow CEA guidelines."
        claims = extractor.extract_claims(text)

        assert len(claims) == 3
        assert claims[0].claim_type == "FACTUAL"
        assert claims[1].claim_type == "CAUSAL"
        assert claims[2].claim_type == "PROCEDURAL"

    def test_supported_claim_passes(self, sample_tool_calls, sample_evidence_chunks) -> None:
        verifier = CitationVerifier(sample_tool_calls, sample_evidence_chunks)
        claim = FactualClaim(
            claim="Plant inventory is currently 8.4 days of stock.",
            claim_type="FACTUAL",
            evidence=[ClaimEvidence(type="tool_call", tool_call_id="tool_valid_001")],
        )
        res = verifier.verify(claim)
        assert res.is_supported is True
        assert res.support_type == "tool_call"
        assert res.source_ref == "tool_valid_001"

    def test_missing_evidence_flagged(self, sample_tool_calls, sample_evidence_chunks) -> None:
        verifier = CitationVerifier(sample_tool_calls, sample_evidence_chunks)
        claim = FactualClaim(
            claim="Plant inventory is 8.4 days.",
            claim_type="FACTUAL",
            evidence=[],
        )
        res = verifier.verify(claim)
        assert res.is_supported is False
        assert "no cited evidence" in res.reason.lower()

    def test_fake_tool_call_id_rejected(self, sample_tool_calls, sample_evidence_chunks) -> None:
        verifier = CitationVerifier(sample_tool_calls, sample_evidence_chunks)
        claim = FactualClaim(
            claim="Plant inventory is 8.4 days.",
            claim_type="FACTUAL",
            evidence=[ClaimEvidence(type="tool_call", tool_call_id="tool_fake_999999")],
        )
        res = verifier.verify(claim)
        assert res.is_supported is False
        assert "fake or unregistered" in res.reason.lower()

    def test_fake_chunk_id_rejected(self, sample_tool_calls, sample_evidence_chunks) -> None:
        verifier = CitationVerifier(sample_tool_calls, sample_evidence_chunks)
        claim = FactualClaim(
            claim="Guidelines mandate 15 to 20 days reserve.",
            claim_type="PROCEDURAL",
            evidence=[ClaimEvidence(type="document", chunk_id="chunk_nonexistent_999")],
        )
        res = verifier.verify(claim)
        assert res.is_supported is False
        assert "fake or unretrieved" in res.reason.lower()

    def test_failed_tool_call_rejected(self, sample_tool_calls, sample_evidence_chunks) -> None:
        verifier = CitationVerifier(sample_tool_calls, sample_evidence_chunks)
        claim = FactualClaim(
            claim="Weather station reported heavy rain.",
            claim_type="FACTUAL",
            evidence=[ClaimEvidence(type="tool_call", tool_call_id="tool_failed_002")],
        )
        res = verifier.verify(claim)
        assert res.is_supported is False
        assert "failed" in res.reason.lower()

    def test_irrelevant_evidence_rejected(self, sample_tool_calls, sample_evidence_chunks) -> None:
        verifier = CitationVerifier(sample_tool_calls, sample_evidence_chunks)
        # Claim claims something unrelated that has zero token overlap with inventory stock tool call
        claim = FactualClaim(
            claim="Transmission line voltage dropped to 400 kilovolts across substation.",
            claim_type="FACTUAL",
            evidence=[ClaimEvidence(type="tool_call", tool_call_id="tool_valid_001")],
        )
        res = verifier.verify(claim)
        assert res.is_supported is False
        assert "does not contain data supporting claim" in res.reason.lower()

    def test_unsupported_claim_filter_labeling(self, sample_tool_calls, sample_evidence_chunks) -> None:
        claim_filter = UnsupportedClaimFilter()
        report = AgentReport(
            plant_id="plant-0000",
            plant_name="Test Plant",
            question="Why risk?",
            summary="Summary",
            risk_level_before=0.1,
            risk_level_after=0.2,
            risk_class="LOW",
            uncertainty_statement="Uncertain",
            recommended_action="Action",
            claims=[
                FactualClaim(
                    claim="Stock is 8.4 days.",
                    claim_type="FACTUAL",
                    evidence=[ClaimEvidence(type="tool_call", tool_call_id="tool_valid_001")],
                ),
                FactualClaim(
                    claim="Fabricated ungrounded claim about lightning strike.",
                    claim_type="FACTUAL",
                    evidence=[ClaimEvidence(type="tool_call", tool_call_id="tool_fake_123")],
                ),
            ],
        )

        filtered_report, flags = claim_filter.filter_report(report, sample_tool_calls, sample_evidence_chunks)
        assert len(flags) == 1
        assert filtered_report.claims[0].status == "SUPPORTED"
        assert filtered_report.claims[1].status == "UNSUPPORTED"
        assert filtered_report.claims[1].claim.startswith("[UNSUPPORTED]")

    def test_agent_refuses_when_data_unavailable(self) -> None:
        orchestrator = get_agent_orchestrator()
        run = orchestrator.investigate("plant-invalid-9999", "Why is risk high?")
        assert run.final_report.risk_level_after == 0.0
        assert "refused" in run.final_report.summary.lower() or "not found" in run.final_report.summary.lower()

    def test_synthetic_data_labeled_in_response(self) -> None:
        orchestrator = get_agent_orchestrator()
        run = orchestrator.investigate("plant-0000", "What is the status?")
        assert run.final_report.is_synthetic_data is True
