from procurement_agent.config import Settings
from procurement_agent.schemas import ProcurementProposal
from procurement_agent.storage import safe_artifact_stem, save_proposal_artifact


def test_safe_artifact_stem_removes_unsafe_characters() -> None:
    assert safe_artifact_stem("Pump/Valve:001") == "Pump_Valve_001"


def test_save_proposal_artifact_writes_json(tmp_path) -> None:
    settings = Settings(
        ENABLE_ARTIFACT_SAVING=True,
        OUTPUT_DIRECTORY=str(tmp_path),
    )
    proposal = ProcurementProposal(request_id="sensor-001", status="partial")

    output_path = save_proposal_artifact(proposal, settings)

    assert output_path is not None
    assert output_path.exists()
    assert '"request_id": "sensor-001"' in output_path.read_text(encoding="utf-8")
