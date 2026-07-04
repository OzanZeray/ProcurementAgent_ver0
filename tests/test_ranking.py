from procurement_agent.ranking import (
    choose_recommended_candidate,
    detect_specification_conflicts,
    find_missing_required_fields,
    rank_candidates,
    requirement_is_satisfied,
)
from procurement_agent.schemas import (
    ComplianceStatus,
    Evidence,
    NormalizedRequirement,
    SourceType,
    VendorCandidate,
)


def test_missing_required_fields_are_exact_field_names() -> None:
    candidate = VendorCandidate(
        vendor_name="Vendor A",
        product_name="Sensor A",
        extracted_specifications={"supply_voltage": "24 VDC"},
    )

    assert find_missing_required_fields(candidate, ["supply_voltage", "output_signal"]) == [
        "output_signal"
    ]


def test_documentation_field_is_satisfied_by_manual_url() -> None:
    candidate = VendorCandidate(
        vendor_name="Vendor A",
        product_name="Lamp A",
        manual_url="https://example.com/lamp.pdf",
        extracted_specifications={"wavelength": "172 nm"},
    )

    assert find_missing_required_fields(candidate, ["wavelength", "documentation"]) == []


def test_conflict_detects_hard_requirement_mismatch() -> None:
    evidence = Evidence(
        evidence_id="ev_1",
        source_type=SourceType.DATASHEET,
        title="Sensor A datasheet",
        quote="Supply voltage: 12 VDC",
    )
    candidate = VendorCandidate(
        vendor_name="Vendor A",
        product_name="Sensor A",
        order_code="A-123",
        extracted_specifications={"supply_voltage": "12 VDC"},
        evidence_ids=["ev_1"],
    )
    requirement = NormalizedRequirement(
        name="supply_voltage",
        value="24 VDC",
        source_text="- 24 VDC supply",
    )

    conflicts = detect_specification_conflicts(candidate, [requirement], {"ev_1": evidence})

    assert len(conflicts) == 1
    assert conflicts[0].field_name == "supply_voltage"
    assert conflicts[0].requested_value == "24 VDC"
    assert conflicts[0].found_value == "12 VDC"


def test_requirement_is_satisfied_handles_minimum_numeric_values() -> None:
    assert requirement_is_satisfied("at least 14", "14")
    assert requirement_is_satisfied(">=10", "24 digital outputs")
    assert not requirement_is_satisfied("at least 14", "12")


def test_requirement_is_satisfied_handles_plc_abbreviation() -> None:
    assert requirement_is_satisfied("programmable logic controller PLC", "PLC")


def test_requirement_is_satisfied_handles_vacuum_valve_phrases() -> None:
    assert requirement_is_satisfied("DN100 ISO-F or ISO-K compatible", "ISO-F DN100")
    assert requirement_is_satisfied("pneumatic actuator", "pneumatically operated")
    assert requirement_is_satisfied(
        "elastomer sealed gate valve",
        "Viton fluoroelastomer (FKM) gate seals",
    )
    assert requirement_is_satisfied(
        "stainless steel or aluminum body acceptable",
        "304 stainless steel",
    )


def test_requirement_is_satisfied_handles_172nm_uv_lamp_phrases() -> None:
    assert requirement_is_satisfied(
        "172 nm ultraviolet excimer lamp or vacuum ultraviolet lamp",
        "172 nm xenon vacuum ultraviolet source / excimer lamp system",
    )
    assert requirement_is_satisfied(
        "matching power supply available from same manufacturer or vendor",
        "complete system includes power supply",
    )
    assert requirement_is_satisfied(
        "air cooled or water cooled acceptable if specified",
        "forced air",
    )


def test_requirement_is_satisfied_handles_modular_daq_phrases() -> None:
    assert requirement_is_satisfied(
        "Modbus RTU or Modbus TCP supported",
        "Modbus/TCP Server via RCM-MTCP",
    )
    assert requirement_is_satisfied(
        "expandable modular system with additional I/O modules; not fixed block I/O",
        "8 I/O modules; hot-swap; automatic parameter setting",
    )
    assert requirement_is_satisfied(
        "DIN rail, rack, or modular backplane mounting",
        "rack/backplane-style modular system",
    )
    assert requirement_is_satisfied(
        "analog input and/or analog output modules available in same family",
        "128 analog peripheral inputs/outputs supported",
    )


def test_rank_candidates_prefers_complete_compliant_candidate() -> None:
    complete = VendorCandidate(
        vendor_name="Vendor A",
        product_name="Sensor A",
        order_code="A-123",
        manual_url="https://example.com/a.pdf",
        product_url="https://example.com/a",
        extracted_specifications={"supply_voltage": "24 VDC", "output_signal": "4-20 mA"},
        evidence_ids=["ev_1", "ev_2"],
        compliance_status=ComplianceStatus.COMPLIANT,
    )
    incomplete = VendorCandidate(
        vendor_name="Vendor B",
        product_name="Sensor B",
        order_code="B-123",
        extracted_specifications={"supply_voltage": "24 VDC"},
        evidence_ids=["ev_3"],
        compliance_status=ComplianceStatus.COMPLIANT,
    )

    ranked = rank_candidates([incomplete, complete], ["supply_voltage", "output_signal"])

    assert ranked[0].order_code == "A-123"
    assert choose_recommended_candidate(ranked).order_code == "A-123"
