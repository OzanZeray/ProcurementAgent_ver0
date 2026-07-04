from fastapi import FastAPI, HTTPException

from procurement_agent import __version__
from procurement_agent.agent import run_procurement_research
from procurement_agent.config import get_settings
from procurement_agent.schemas import ProcurementProposal, ProcurementRequest
from procurement_agent.storage import save_proposal_artifact

settings = get_settings()
app = FastAPI(title=settings.service_name, version=__version__)


@app.get("/health")
def health() -> dict[str, str | int | bool]:
    """Return service health metadata."""

    return {
        "service": settings.service_name,
        "version": __version__,
        "minimum_vendor_count": settings.default_minimum_vendor_count,
        "hosted_web_search": settings.enable_hosted_web_search,
    }


@app.post("/proposals", response_model=ProcurementProposal)
async def create_procurement_proposal(request: ProcurementRequest) -> ProcurementProposal:
    """Create one synchronous procurement proposal for an orchestrator call."""

    try:
        proposal = await run_procurement_research(request, settings)
        save_proposal_artifact(proposal, settings)
        return proposal
    except TimeoutError as exc:
        raise HTTPException(status_code=504, detail="Procurement research timed out") from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


def main() -> None:
    """Run the development API server."""

    import uvicorn

    uvicorn.run("procurement_agent.api:app", host="127.0.0.1", port=8000, reload=True)
