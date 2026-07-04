import asyncio
from typing import Any

from agents import Agent, AgentOutputSchema, Runner, WebSearchTool

from procurement_agent.config import Settings, get_settings
from procurement_agent.prompts import PROCUREMENT_AGENT_INSTRUCTIONS
from procurement_agent.requirements import parse_markdown_requirements
from procurement_agent.schemas import ProcurementProposal, ProcurementRequest
from procurement_agent.tools import (
    extract_pdf_text_from_url,
    fetch_vendor_page,
    record_specification_conflict,
    record_vendor_evidence,
    render_vendor_page_with_browser,
)


def build_procurement_agent(settings: Settings | None = None) -> Agent:
    """Create the OpenAI Agents SDK procurement research agent."""

    active_settings = settings or get_settings()
    tools: list[Any] = [
        fetch_vendor_page,
        render_vendor_page_with_browser,
        extract_pdf_text_from_url,
        record_vendor_evidence,
        record_specification_conflict,
    ]

    if active_settings.enable_hosted_web_search:
        tools.insert(0, WebSearchTool())

    return Agent(
        name="ProcurementResearchAgent",
        instructions=PROCUREMENT_AGENT_INSTRUCTIONS,
        model=active_settings.openai_model,
        tools=tools,
        output_type=AgentOutputSchema(ProcurementProposal, strict_json_schema=False),
    )


async def run_procurement_research(
    request: ProcurementRequest,
    settings: Settings | None = None,
) -> ProcurementProposal:
    """Run procurement research and return the agent-authored structured proposal."""

    active_settings = settings or get_settings()
    agent = build_procurement_agent(active_settings)
    agent_input = _build_agent_input(request)

    run_result = await asyncio.wait_for(
        Runner.run(agent, agent_input, max_turns=active_settings.max_agent_turns),
        timeout=active_settings.request_timeout_seconds,
    )
    proposal = _coerce_proposal(run_result.final_output)
    return normalize_agent_proposal(proposal, request)


def normalize_agent_proposal(
    proposal: ProcurementProposal,
    request: ProcurementRequest,
) -> ProcurementProposal:
    """Fill only transport metadata; do not re-rank or re-check agent output."""

    return proposal.model_copy(
        update={
            "request_id": proposal.request_id or request.request_id,
            "normalized_requirements": proposal.normalized_requirements
            or parse_markdown_requirements(request),
        }
    )


def _build_agent_input(request: ProcurementRequest) -> str:
    """Build the model input while preserving the user's markdown verbatim."""

    return f"""
Procurement request ID: {request.request_id or "not provided"}
Minimum distinct vendors to research: {request.minimum_vendor_count}
Allow inferred equivalents: false
Required fields: {request.required_fields}
Preferred regions: {request.preferred_regions}
Currency preferences: {request.currency_preferences}

Markdown requirements:
{request.markdown_requirements}
"""


def _coerce_proposal(final_output: object) -> ProcurementProposal:
    """Validate the agent output as a ProcurementProposal."""

    if isinstance(final_output, ProcurementProposal):
        return final_output
    if isinstance(final_output, dict):
        return ProcurementProposal.model_validate(final_output)
    if isinstance(final_output, str):
        return ProcurementProposal.model_validate_json(final_output)
    return ProcurementProposal.model_validate(final_output)
