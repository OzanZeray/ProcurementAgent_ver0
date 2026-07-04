from datetime import UTC, datetime
from uuid import uuid4

from agents import function_tool

from procurement_agent.schemas import Evidence, SourceType, SpecificationConflict


@function_tool
def record_vendor_evidence(
    source_type: SourceType,
    title: str,
    quote: str,
    url: str | None = None,
    page_number: int | None = None,
) -> Evidence:
    """Create a validated evidence record from a vendor page, manual, or datasheet."""

    return Evidence(
        evidence_id=f"ev_{uuid4().hex[:12]}",
        source_type=source_type,
        url=url,
        title=title,
        quote=quote,
        page_number=page_number,
        retrieved_at=datetime.now(UTC),
    )


@function_tool
def record_specification_conflict(
    field_name: str,
    requested_value: str,
    found_value: str,
    note: str,
    candidate_order_code: str | None = None,
    evidence_id: str | None = None,
) -> SpecificationConflict:
    """Create a validated specification conflict record."""

    return SpecificationConflict(
        field_name=field_name,
        requested_value=requested_value,
        found_value=found_value,
        candidate_order_code=candidate_order_code,
        evidence_id=evidence_id,
        note=note,
    )
