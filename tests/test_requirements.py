from procurement_agent.requirements import normalize_requirement_name, parse_markdown_requirements
from procurement_agent.schemas import ProcurementRequest


def test_normalize_requirement_name_creates_snake_case() -> None:
    assert normalize_requirement_name("Supply Voltage (DC)") == "supply_voltage_dc"


def test_parse_markdown_requirements_keeps_original_source_text() -> None:
    request = ProcurementRequest(
        markdown_requirements="""
- Supply voltage: 24 VDC
- Output signal: 4-20 mA
""",
        required_fields=["supply_voltage", "output_signal"],
    )

    requirements = parse_markdown_requirements(request)

    assert [item.name for item in requirements] == ["supply_voltage", "output_signal"]
    assert requirements[0].value == "24 VDC"
    assert requirements[0].source_text == "- Supply voltage: 24 VDC"
