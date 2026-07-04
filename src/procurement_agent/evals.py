from pathlib import Path

from pydantic import BaseModel, ConfigDict, Field

from procurement_agent.schemas import ComplianceStatus, ProcurementProposal


class ProposalScore(BaseModel):
    model_config = ConfigDict(extra="forbid")

    passed: bool
    score: float = Field(ge=0, le=100)
    checks: dict[str, bool]
    notes: list[str] = Field(default_factory=list)


def score_procurement_proposal(
    proposal: ProcurementProposal,
    required_fields: list[str],
    minimum_vendor_count: int = 5,
) -> ProposalScore:
    """Score a completed proposal against procurement quality gates."""

    recommended = proposal.recommended_candidate
    researched_enough_vendors = proposal.researched_vendor_count >= minimum_vendor_count
    has_recommendation = recommended is not None
    has_order_code = bool(recommended and recommended.order_code)
    has_manual = bool(recommended and recommended.manual_url)
    is_compliant = bool(recommended and recommended.compliance_status == ComplianceStatus.COMPLIANT)
    required_fields_present = bool(
        recommended
        and all(field in recommended.extracted_specifications for field in required_fields)
    )
    conflicts_reported = bool(proposal.conflicts) or not any(
        candidate.compliance_status == ComplianceStatus.NON_COMPLIANT
        for candidate in proposal.candidates
    )

    checks = {
        "researched_enough_vendors": researched_enough_vendors,
        "has_recommendation": has_recommendation,
        "has_order_code": has_order_code,
        "has_manual": has_manual,
        "is_compliant": is_compliant,
        "required_fields_present": required_fields_present,
        "conflicts_reported": conflicts_reported,
    }
    passed_count = sum(1 for passed in checks.values() if passed)
    score = round((passed_count / len(checks)) * 100, 2)
    notes = [
        check_name
        for check_name, passed in checks.items()
        if not passed
    ]

    return ProposalScore(
        passed=all(checks.values()),
        score=score,
        checks=checks,
        notes=notes,
    )


def score_proposal_file(
    proposal_path: Path,
    required_fields: list[str],
    minimum_vendor_count: int = 5,
) -> ProposalScore:
    """Load and score a saved proposal artifact."""

    proposal = ProcurementProposal.model_validate_json(
        proposal_path.read_text(encoding="utf-8")
    )
    return score_procurement_proposal(proposal, required_fields, minimum_vendor_count)
