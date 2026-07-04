import json
from pathlib import Path

from procurement_agent.schemas import ProcurementRequest


def test_eval_fixtures_contain_valid_procurement_requests() -> None:
    fixture_paths = Path("evals/fixtures").glob("*.json")

    loaded = 0
    for fixture_path in fixture_paths:
        fixture = json.loads(fixture_path.read_text(encoding="utf-8"))
        ProcurementRequest.model_validate(fixture["request"])
        assert fixture["acceptance_checks"]
        loaded += 1

    assert loaded >= 3
