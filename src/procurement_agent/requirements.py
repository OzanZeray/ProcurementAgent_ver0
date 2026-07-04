import re

from procurement_agent.schemas import NormalizedRequirement, ProcurementRequest

FIELD_NAME_PATTERN = re.compile(r"[^a-zA-Z0-9]+")


def normalize_requirement_name(raw_name: str) -> str:
    """Convert a markdown label into a stable snake-case requirement name."""

    normalized = FIELD_NAME_PATTERN.sub("_", raw_name.strip().lower()).strip("_")
    return normalized or "requirement"


def parse_markdown_requirements(request: ProcurementRequest) -> list[NormalizedRequirement]:
    """Extract conservative requirement records from markdown lines."""

    requirements: list[NormalizedRequirement] = []
    for line in request.markdown_requirements.splitlines():
        clean_line = line.strip()
        if not clean_line:
            continue

        clean_line = clean_line.removeprefix("-").removeprefix("*").strip()
        if ":" in clean_line:
            raw_name, raw_value = clean_line.split(":", 1)
            name = normalize_requirement_name(raw_name)
            value = raw_value.strip()
        else:
            name = normalize_requirement_name(clean_line[:48])
            value = clean_line

        if not value:
            continue

        requirements.append(
            NormalizedRequirement(
                name=name,
                value=value,
                is_hard_requirement=True,
                source_text=line,
            )
        )

    return requirements
