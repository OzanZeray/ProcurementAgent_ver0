from procurement_agent.evals import score_procurement_proposal
from procurement_agent.schemas import ComplianceStatus, ProcurementProposal, VendorCandidate


def test_score_procurement_proposal_passes_complete_recommendation() -> None:
    candidate = VendorCandidate(
        vendor_name="Vendor A",
        product_name="Sensor A",
        order_code="A-123",
        manual_url="https://example.com/manual.pdf",
        extracted_specifications={
            "supply_voltage": "24 VDC",
            "output_signal": "4-20 mA",
        },
        compliance_status=ComplianceStatus.COMPLIANT,
    )
    proposal = ProcurementProposal(
        researched_vendor_count=5,
        candidates=[candidate],
        recommended_candidate=candidate,
    )

    score = score_procurement_proposal(
        proposal,
        required_fields=["supply_voltage", "output_signal"],
    )

    assert score.passed
    assert score.score == 100


def test_score_procurement_proposal_identifies_missing_order_code() -> None:
    candidate = VendorCandidate(
        vendor_name="Vendor A",
        product_name="Sensor A",
        manual_url="https://example.com/manual.pdf",
        extracted_specifications={"supply_voltage": "24 VDC"},
        compliance_status=ComplianceStatus.COMPLIANT,
    )
    proposal = ProcurementProposal(
        researched_vendor_count=4,
        candidates=[candidate],
        recommended_candidate=candidate,
    )

    score = score_procurement_proposal(proposal, required_fields=["supply_voltage"])

    assert not score.passed
    assert "researched_enough_vendors" in score.notes
    assert "has_order_code" in score.notes
