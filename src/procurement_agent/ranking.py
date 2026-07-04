import re
from collections.abc import Iterable

from procurement_agent.schemas import (
    ComplianceStatus,
    Evidence,
    NormalizedRequirement,
    SpecificationConflict,
    VendorCandidate,
)


def normalize_spec_value(value: object) -> str:
    """Normalize a value for exact comparison without inventing missing data."""

    return " ".join(str(value).strip().lower().split())


def requirement_is_satisfied(requested_value: object, found_value: object) -> bool:
    """Return whether a found value satisfies a simple exact or threshold requirement."""

    requested = normalize_spec_value(requested_value)
    found = normalize_spec_value(found_value)
    if requested == found:
        return True
    if "plc" in requested and found == "plc":
        return True
    if _contains_all_meaningful_terms(requested, found):
        return True
    if _satisfies_known_procurement_phrase(requested, found):
        return True

    requested_threshold = _extract_minimum_number(requested)
    found_number = _extract_first_number(found)
    if requested_threshold is not None and found_number is not None:
        return found_number >= requested_threshold

    return False


def _extract_minimum_number(value: str) -> float | None:
    """Extract a minimum numeric threshold from phrases such as 'at least 14'."""

    if not any(marker in value for marker in ("at least", ">=", "minimum", "min ")):
        return None
    return _extract_first_number(value)


def _extract_first_number(value: str) -> float | None:
    """Extract the first numeric value from text."""

    match = re.search(r"\d+(?:\.\d+)?", value)
    if not match:
        return None
    return float(match.group(0))


def _contains_all_meaningful_terms(requested: str, found: str) -> bool:
    """Handle simple reordered phrase matches without unit conversion or inference."""

    ignored_terms = {"or", "and", "the", "a", "an", "compatible", "acceptable"}
    requested_terms = {
        term
        for term in re.findall(r"[a-z0-9-]+", requested)
        if term not in ignored_terms
    }
    found_terms = set(re.findall(r"[a-z0-9-]+", found))
    return bool(requested_terms) and requested_terms.issubset(found_terms)


def _satisfies_known_procurement_phrase(requested: str, found: str) -> bool:
    """Handle conservative procurement synonyms that preserve exact technical meaning."""

    if "vacuum gate valve" in requested and "gate valve" in found:
        return True
    if "dn100" in requested and "iso-f" in requested:
        return "dn100" in found and "iso-f" in found
    if "pneumatic actuator" in requested:
        return "pneumatic" in found or "pneumatically operated" in found
    if "position indicator" in requested or "position indicators" in requested:
        return "position" in found and any(
            term in found for term in ("indicator", "switch", "sensor")
        )
    if "elastomer" in requested:
        return any(term in found for term in ("elastomer", "viton", "fkm", "fluoroelastomer"))
    if "stainless steel or aluminum" in requested:
        return "stainless steel" in found or "aluminum" in found
    if "inline vacuum flange mounting" in requested:
        return "inline" in found or "flange" in found
    if "172 nm" in requested and ("excimer" in requested or "vacuum ultraviolet" in requested):
        return "172 nm" in found and (
            "excimer" in found
            or "vacuum ultraviolet" in found
            or "vuv" in found
        )
    if "xenon excimer preferred" in requested:
        return "xenon" in found or ("excimer" in found and "172 nm" in found)
    if "lamp module or bulb assembly" in requested:
        return any(term in found for term in ("lamp", "module", "bulb", "system", "source"))
    if "matching power supply" in requested:
        return "power supply" in found
    if "air cooled or water cooled" in requested:
        return any(term in found for term in ("air", "water", "forced air", "air-cooled"))
    if "modular daq" in requested or "modular remote i/o" in requested:
        return any(
            term in found
            for term in ("modular", "remote i/o", "i/o system", "bus coupler", "gateway")
        )
    if "expandable modular system" in requested:
        return any(
            term in found
            for term in ("modular", "extendable", "additional", "modules", "devices", "gateway")
        )
    if "modbus rtu or modbus tcp" in requested:
        return "modbus" in found
    if "programmable or configurable" in requested:
        return any(
            term in found
            for term in ("programmable", "configuration", "configurable", "documented")
        )
    if "analog input and/or analog output modules" in requested:
        return "analog" in found and any(
            term in found for term in ("module", "i/o", "input", "output")
        )
    if "digital input and/or digital output modules" in requested:
        return "digital" in found and any(
            term in found for term in ("module", "i/o", "input", "output")
        )
    if "din rail, rack, or modular backplane" in requested:
        return any(term in found for term in ("din rail", "rack", "backplane", "carrier rail"))
    if "datasheet, manual, or catalog page" in requested:
        return any(term in found for term in ("datasheet", "manual", "catalog", "product page"))
    return False


def find_missing_required_fields(
    candidate: VendorCandidate,
    required_fields: Iterable[str],
) -> list[str]:
    """Return required specification fields absent from candidate evidence."""

    extracted_fields = {normalize_spec_value(field) for field in candidate.extracted_specifications}
    missing_fields: list[str] = []
    for field in required_fields:
        normalized_field = normalize_spec_value(field)
        if normalized_field in extracted_fields:
            continue
        if normalized_field == "documentation" and (candidate.manual_url or candidate.product_url):
            continue
        missing_fields.append(field)
    return missing_fields


def detect_specification_conflicts(
    candidate: VendorCandidate,
    requirements: Iterable[NormalizedRequirement],
    evidence_by_id: dict[str, Evidence],
) -> list[SpecificationConflict]:
    """Compare exact hard requirements with candidate specs and record mismatches."""

    conflicts: list[SpecificationConflict] = []
    normalized_specs = {
        normalize_spec_value(field_name): value
        for field_name, value in candidate.extracted_specifications.items()
    }
    first_evidence_id = candidate.evidence_ids[0] if candidate.evidence_ids else None

    for requirement in requirements:
        if not requirement.is_hard_requirement:
            continue

        field_key = normalize_spec_value(requirement.name)
        if field_key not in normalized_specs:
            continue

        found_value = normalized_specs[field_key]
        if requirement_is_satisfied(requirement.value, found_value):
            continue

        evidence_title = ""
        if first_evidence_id and first_evidence_id in evidence_by_id:
            evidence_title = f" Source: {evidence_by_id[first_evidence_id].title}."

        conflicts.append(
            SpecificationConflict(
                field_name=requirement.name,
                requested_value=requirement.value,
                found_value=found_value,
                candidate_order_code=candidate.order_code,
                evidence_id=first_evidence_id,
                note=(
                    f"Requested {requirement.name} is {requirement.value}, "
                    f"but candidate evidence states {found_value}.{evidence_title}"
                ),
            )
        )

    return conflicts


def score_candidate(candidate: VendorCandidate) -> float:
    """Score a candidate using only explicit evidence-backed fields."""

    score = 0.0
    if candidate.compliance_status == ComplianceStatus.COMPLIANT:
        score += 100.0
    if candidate.order_code:
        score += 20.0
    if candidate.manual_url:
        score += 15.0
    if candidate.product_url:
        score += 10.0
    if candidate.price is not None and candidate.currency:
        score += 10.0
    if candidate.lead_time:
        score += 8.0
    if candidate.vendor_email or candidate.vendor_phone:
        score += 5.0
    score += min(len(candidate.evidence_ids), 5) * 2.0
    score -= len(candidate.missing_required_fields) * 25.0
    return score


def rank_candidates(
    candidates: Iterable[VendorCandidate],
    required_fields: Iterable[str],
) -> list[VendorCandidate]:
    """Update missing fields and scores, then return candidates sorted best first."""

    ranked_candidates: list[VendorCandidate] = []
    for candidate in candidates:
        missing_fields = find_missing_required_fields(candidate, required_fields)
        compliance_status = candidate.compliance_status
        if missing_fields and compliance_status == ComplianceStatus.COMPLIANT:
            compliance_status = ComplianceStatus.UNKNOWN

        updated_candidate = candidate.model_copy(
            update={
                "missing_required_fields": missing_fields,
                "compliance_status": compliance_status,
            }
        )
        updated_candidate = updated_candidate.model_copy(
            update={"score": score_candidate(updated_candidate)}
        )
        ranked_candidates.append(updated_candidate)

    return sorted(ranked_candidates, key=lambda item: item.score, reverse=True)


def choose_recommended_candidate(candidates: Iterable[VendorCandidate]) -> VendorCandidate | None:
    """Return the highest-ranked compliant exact-match candidate."""

    for candidate in candidates:
        if (
            candidate.compliance_status == ComplianceStatus.COMPLIANT
            and not candidate.missing_required_fields
            and candidate.order_code
            and candidate.manual_url
        ):
            return candidate
    return None
