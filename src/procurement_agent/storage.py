import json
import re
from pathlib import Path

from procurement_agent.config import Settings
from procurement_agent.schemas import ProcurementProposal

SAFE_FILENAME_PATTERN = re.compile(r"[^a-zA-Z0-9_.-]+")


def safe_artifact_stem(request_id: str | None) -> str:
    """Create a filesystem-safe artifact name stem."""

    if not request_id:
        return "procurement-proposal"
    cleaned = SAFE_FILENAME_PATTERN.sub("_", request_id).strip("._")
    return cleaned or "procurement-proposal"


def save_proposal_artifact(
    proposal: ProcurementProposal,
    settings: Settings,
) -> Path | None:
    """Persist the final proposal JSON for auditability when enabled."""

    if not settings.enable_artifact_saving:
        return None

    output_directory = Path(settings.output_directory)
    output_directory.mkdir(parents=True, exist_ok=True)
    output_path = output_directory / f"{safe_artifact_stem(proposal.request_id)}.json"
    output_path.write_text(
        json.dumps(proposal.model_dump(mode="json"), indent=2, ensure_ascii=True),
        encoding="utf-8",
    )
    return output_path
