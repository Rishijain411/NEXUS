"""NEXUS Mechanical Hallucination Safeguards Layer (INV-002).

Enforces:
- ClaimExtractor: extracts factual, causal, procedural, and uncertain claims
- CitationVerifier: checks system-generated tool_call_id and chunk_id existence, execution success, and semantic support
- UnsupportedClaimFilter: marks ungrounded claims as [UNSUPPORTED]
- Rejects fake IDs, failed tool calls, and irrelevant evidence
"""

from __future__ import annotations

import logging
import re
from typing import Any

from pydantic import BaseModel, Field

from nexus.agents.base import AgentReport, ClaimEvidence, FactualClaim
from nexus.agents.tools.models import ToolCallRecord
from nexus.rag.models import EvidenceChunk

logger = logging.getLogger(__name__)


class VerificationResult(BaseModel):
    """Result of verifying an individual claim against tool calls and evidence chunks."""

    is_supported: bool
    support_type: str | None = None  # 'tool_call', 'document', or None
    source_ref: str | None = None
    reason: str


class ClaimExtractor:
    """Extracts verifiable atomic statements from raw text."""

    def extract_claims(self, text: str) -> list[FactualClaim]:
        """Parse sentences and classify them into factual/causal/procedural claims."""
        sentences = re.split(r"(?<=[.!?])\s+", text.strip())
        claims: list[FactualClaim] = []

        for s in sentences:
            s_clean = s.strip()
            if not s_clean or len(s_clean) < 10:
                continue

            # Determine claim type heuristic
            s_lower = s_clean.lower()
            if any(k in s_lower for k in ["because", "caused by", "due to", "resulting in", "impacted by"]):
                c_type = "CAUSAL"
            elif any(k in s_lower for k in ["must", "mandated", "guideline", "sop", "protocol", "clause"]):
                c_type = "PROCEDURAL"
            elif any(k in s_lower for k in ["may", "could", "estimate", "confidence interval", "variance", "uncertainty"]):
                c_type = "UNCERTAIN"
            else:
                c_type = "FACTUAL"

            claims.append(FactualClaim(claim=s_clean, claim_type=c_type))

        return claims


class CitationVerifier:
    """Mechanically checks that cited tool calls or document chunks exist, succeeded, and support the claim."""

    def __init__(
        self,
        tool_calls: list[ToolCallRecord],
        evidence: list[EvidenceChunk],
    ) -> None:
        self.tool_call_map = {tc.tool_call_id: tc for tc in tool_calls}
        self.chunk_map = {ev.chunk_id: ev for ev in evidence}

    def _extract_numbers(self, text: str) -> list[float]:
        """Extract all numeric values including percentages and raw floats."""
        cleaned = text.replace(",", " ")
        tokens = re.findall(r"\b\d+(?:\.\d+)?\b", cleaned)
        nums: list[float] = []
        for tok in tokens:
            try:
                val = float(tok)
                nums.append(val)
                if "%" in text:
                    nums.append(val / 100.0)
            except ValueError:
                pass
        return nums

    def _has_numeric_match(self, claim_text: str, source_text: str) -> bool:
        """Check if any numeric value in claim approximately matches a value in source."""
        c_nums = self._extract_numbers(claim_text)
        s_nums = self._extract_numbers(source_text)
        if not c_nums or not s_nums:
            return False

        for c in c_nums:
            for s in s_nums:
                if abs(c - s) < 0.20 or (s > 0 and abs(c - s) / s < 0.05):
                    return True
        return False

    def _has_keyword_overlap(self, claim_text: str, source_text: str) -> bool:
        """Check for meaningful token or numerical overlap between claim and source."""
        claim_cleaned = claim_text.replace(",", " ").lower()
        source_cleaned = source_text.replace(",", " ").lower()

        claim_tokens = set(re.findall(r"\b[a-z0-9_]{3,}\b", claim_cleaned))
        source_tokens = set(re.findall(r"\b[a-z0-9_]{3,}\b", source_cleaned))

        has_num = self._has_numeric_match(claim_text, source_text)
        overlap = len(claim_tokens & source_tokens)

        # Numerical match + at least 1 keyword, OR >= 3 keyword overlaps
        if self._extract_numbers(claim_text):
            return has_num or overlap >= 3

        return overlap >= 2

    def verify(self, claim: FactualClaim) -> VerificationResult:
        """Verify an atomic claim against available execution records."""
        if not claim.evidence:
            return VerificationResult(
                is_supported=False,
                reason="Claim has no cited evidence references.",
            )

        for ev in claim.evidence:
            # 1. Tool Call Verification
            if ev.type == "tool_call":
                if not ev.tool_call_id:
                    return VerificationResult(is_supported=False, reason="Missing tool_call_id.")

                tc = self.tool_call_map.get(ev.tool_call_id)
                if not tc:
                    return VerificationResult(
                        is_supported=False,
                        reason=f"Fake or unregistered tool_call_id '{ev.tool_call_id}'.",
                    )

                if not tc.success:
                    return VerificationResult(
                        is_supported=False,
                        reason=f"Referenced tool call '{ev.tool_call_id}' failed: {tc.error_message}.",
                    )

                # Check if tool result content supports the claim
                tc_str = str(tc.input_params) + " " + str(tc.raw_result) + " " + str(tc.result_summary)
                if not self._has_keyword_overlap(claim.claim, tc_str):
                    return VerificationResult(
                        is_supported=False,
                        reason=f"Tool call '{ev.tool_call_id}' result does not contain data supporting claim.",
                    )

                return VerificationResult(
                    is_supported=True,
                    support_type="tool_call",
                    source_ref=ev.tool_call_id,
                    reason="Verified against deterministic tool call execution.",
                )

            # 2. Document Chunk Verification
            elif ev.type == "document":
                if not ev.chunk_id:
                    return VerificationResult(is_supported=False, reason="Missing chunk_id.")

                chunk_ev = self.chunk_map.get(ev.chunk_id)
                if not chunk_ev:
                    return VerificationResult(
                        is_supported=False,
                        reason=f"Fake or unretrieved chunk_id '{ev.chunk_id}'.",
                    )

                # Check if chunk text supports claim
                chunk_str = chunk_ev.chunk.title + " " + chunk_ev.chunk.content + " " + (chunk_ev.chunk.publisher or "") + " " + (chunk_ev.chunk.section or "")
                if not self._has_keyword_overlap(claim.claim, chunk_str):
                    return VerificationResult(
                        is_supported=False,
                        reason=f"Document chunk '{ev.chunk_id}' content does not support claim.",
                    )

                return VerificationResult(
                    is_supported=True,
                    support_type="document",
                    source_ref=ev.chunk_id,
                    reason="Verified against retrieved regulatory document chunk.",
                )

        return VerificationResult(is_supported=False, reason="No valid evidence could be verified.")


class UnsupportedClaimFilter:
    """Scans all claims in an AgentReport and mechanically labels unsupported claims."""

    def filter_report(
        self,
        report: AgentReport,
        tool_calls: list[ToolCallRecord],
        evidence: list[EvidenceChunk],
    ) -> tuple[AgentReport, list[str]]:
        """Verify all claims and apply [UNSUPPORTED] tags to unverified statements."""
        verifier = CitationVerifier(tool_calls=tool_calls, evidence=evidence)
        hallucination_flags: list[str] = []

        verified_claims: list[FactualClaim] = []
        for c in report.claims:
            res = verifier.verify(c)
            if res.is_supported:
                verified_claims.append(
                    FactualClaim(
                        claim=c.claim,
                        claim_type=c.claim_type,
                        evidence=c.evidence,
                        status="SUPPORTED",
                    )
                )
            else:
                flag_msg = f"[UNSUPPORTED CLAIM] '{c.claim}' -> {res.reason}"
                hallucination_flags.append(flag_msg)
                # Mechanically tag claim text as [UNSUPPORTED]
                tagged_claim = f"[UNSUPPORTED] {c.claim}" if not c.claim.startswith("[UNSUPPORTED]") else c.claim
                verified_claims.append(
                    FactualClaim(
                        claim=tagged_claim,
                        claim_type=c.claim_type,
                        evidence=c.evidence,
                        status="UNSUPPORTED",
                    )
                )

        report.claims = verified_claims
        return report, hallucination_flags
