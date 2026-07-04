import argparse
import json
from pathlib import Path

from procurement_agent.evals import score_proposal_file


def main() -> None:
    """Score a saved procurement proposal artifact from the command line."""

    parser = argparse.ArgumentParser(description="Score a procurement proposal JSON artifact.")
    parser.add_argument("proposal_path", type=Path)
    parser.add_argument("--required-field", action="append", default=[])
    parser.add_argument("--minimum-vendor-count", type=int, default=5)
    args = parser.parse_args()

    score = score_proposal_file(
        proposal_path=args.proposal_path,
        required_fields=args.required_field,
        minimum_vendor_count=args.minimum_vendor_count,
    )
    print(json.dumps(score.model_dump(mode="json"), indent=2))
