from datetime import UTC, datetime
from enum import StrEnum
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, HttpUrl, field_validator, model_validator

DATE_HYPHENS = str.maketrans({
    "\u2010": "-",
    "\u2011": "-",
    "\u2012": "-",
    "\u2013": "-",
    "\u2014": "-",
    "\u2015": "-",
})


class SourceType(StrEnum):
    VENDOR_PAGE = "vendor_page"
    MANUAL = "manual"
    DATASHEET = "datasheet"
    CATALOG = "catalog"
    DISTRIBUTOR_PAGE = "distributor_page"
    EMAIL = "email"
    OTHER = "other"

    @classmethod
    def _missing_(cls, value: object) -> "SourceType | None":
        if isinstance(value, str) and value.strip().lower() in {"search", "web_search"}:
            return cls.OTHER
        return None


class ComplianceStatus(StrEnum):
    COMPLIANT = "compliant"
    NON_COMPLIANT = "non_compliant"
    UNKNOWN = "unknown"

    @classmethod
    def _missing_(cls, value: object) -> "ComplianceStatus | None":
        if isinstance(value, str) and value.strip().lower() in {"partial", "partially_compliant"}:
            return cls.UNKNOWN
        return None


class ProcurementRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    request_id: str | None = Field(
        default=None,
        description="External orchestrator correlation ID.",
    )
    markdown_requirements: str = Field(
        min_length=1,
        description="Raw markdown procurement request.",
    )
    minimum_vendor_count: int = Field(default=5, ge=5)
    allow_inferred_equivalents: bool = Field(default=False)
    required_fields: list[str] = Field(default_factory=list)
    preferred_regions: list[str] = Field(default_factory=list)
    currency_preferences: list[str] = Field(default_factory=list)

    @model_validator(mode="after")
    def reject_inferred_equivalents(self) -> "ProcurementRequest":
        if self.allow_inferred_equivalents:
            raise ValueError("allow_inferred_equivalents must remain false for this agent")
        return self


class NormalizedRequirement(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1)
    value: str = Field(min_length=1)
    unit: str | None = None
    is_hard_requirement: bool = True
    source_text: str = Field(min_length=1)


class Evidence(BaseModel):
    model_config = ConfigDict(extra="forbid")

    evidence_id: str = Field(min_length=1)
    source_type: SourceType
    url: HttpUrl | None = None
    title: str = Field(min_length=1)
    quote: str = Field(min_length=1, max_length=1200)
    page_number: int | None = Field(default=None, ge=1)
    retrieved_at: datetime = Field(default_factory=lambda: datetime.now(UTC))

    @field_validator("retrieved_at", mode="before")
    @classmethod
    def normalize_retrieved_at(cls, value: object) -> object:
        if isinstance(value, str):
            return value.translate(DATE_HYPHENS)
        return value


class LinkCandidate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    label: str = Field(min_length=1)
    url: HttpUrl
    reason: str = Field(min_length=1)


class WebPageExtraction(BaseModel):
    model_config = ConfigDict(extra="forbid")

    url: HttpUrl
    title: str
    status_code: int
    text_excerpt: str
    links: list[LinkCandidate] = Field(default_factory=list)


class BrowserPageExtraction(BaseModel):
    model_config = ConfigDict(extra="forbid")

    url: HttpUrl
    title: str
    text_excerpt: str
    links: list[LinkCandidate] = Field(default_factory=list)
    screenshot_path: str | None = None


class PdfExtraction(BaseModel):
    model_config = ConfigDict(extra="forbid")

    url: HttpUrl
    page_count: int = Field(ge=0)
    text_excerpt: str
    page_text: dict[int, str] = Field(default_factory=dict)


class VendorCandidate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    vendor_name: str = Field(min_length=1)
    vendor_email: str | None = None
    vendor_phone: str | None = None
    vendor_website: HttpUrl | None = None
    product_name: str = Field(min_length=1)
    manufacturer_name: str | None = None
    order_code: str | None = None
    price: float | None = Field(default=None, ge=0)
    currency: str | None = None
    lead_time: str | None = None
    product_url: HttpUrl | None = None
    manual_url: HttpUrl | None = None
    extracted_specifications: dict[str, str] = Field(default_factory=dict)
    evidence_ids: list[str] = Field(default_factory=list)
    compliance_status: ComplianceStatus = ComplianceStatus.UNKNOWN
    missing_required_fields: list[str] = Field(default_factory=list)
    score: float = 0.0

    @field_validator("currency")
    @classmethod
    def normalize_currency(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return value.strip().upper()

    @field_validator("extracted_specifications", mode="before")
    @classmethod
    def remove_unknown_specification_values(cls, value: object) -> object:
        if not isinstance(value, dict):
            return value
        return {
            str(field_name): str(field_value)
            for field_name, field_value in value.items()
            if field_value not in (None, "")
        }


class SpecificationConflict(BaseModel):
    model_config = ConfigDict(extra="forbid")

    field_name: str = Field(min_length=1)
    requested_value: str = Field(min_length=1)
    found_value: str = Field(min_length=1)
    candidate_order_code: str | None = None
    evidence_id: str | None = None
    note: str = Field(min_length=1)


class ProcurementProposal(BaseModel):
    model_config = ConfigDict(extra="ignore")

    request_id: str | None = None
    normalized_requirements: list[NormalizedRequirement] = Field(default_factory=list)
    researched_vendor_count: int = Field(default=0, ge=0)
    candidates: list[VendorCandidate] = Field(default_factory=list)
    recommended_candidate: VendorCandidate | None = None
    conflicts: list[SpecificationConflict] = Field(default_factory=list)
    evidence: list[Evidence] = Field(default_factory=list)
    human_review_required: bool = True
    review_reasons: list[str] = Field(default_factory=list)
    status: Literal["complete", "partial", "failed"] = "partial"
    raw_agent_notes: str | None = None


class AgentToolPayload(BaseModel):
    """Generic tool return wrapper for future persistent storage adapters."""

    kind: str
    payload: dict[str, Any]
