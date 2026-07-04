# Procurement Research Agent

Evidence-first OpenAI Agent service for autonomous procurement research.

The agent accepts markdown requirements from an orchestrator, researches at least five vendors, reads vendor manuals or datasheets, extracts exact specifications, records clashes, and returns an agent-authored procurement proposal with exact product/order-code evidence.

## Run Locally

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -e ".[dev]"
copy .env.example .env
uvicorn procurement_agent.api:app --reload
```

## API

`POST /proposals`

```json
{
  "request_id": "pump-001",
  "markdown_requirements": "Need a 24 VDC industrial pressure sensor...\nHard requirements:\n- 24 VDC supply\n- 4-20 mA output\n- G1/4 process connection",
  "minimum_vendor_count": 5,
  "allow_inferred_equivalents": false,
  "required_fields": ["supply_voltage", "output_signal", "process_connection"]
}
```

The response is a `ProcurementProposal` with candidates, evidence, conflicts, and a recommended exact-match candidate when the agent can defend one.

## Orchestrator Contract

- The orchestrator calls `POST /proposals` synchronously.
- The request body is `ProcurementRequest`.
- The response body is `ProcurementProposal`.
- `allow_inferred_equivalents` must be `false`.
- `minimum_vendor_count` must be at least `5`.
- The service writes an audit JSON file to `outputs/proposals` when `ENABLE_ARTIFACT_SAVING=true`.

## Local Checks

```powershell
python -m pytest
python -m ruff check .
python -c "from procurement_agent.api import app; print(app.title)"
```

Score a saved proposal artifact:

```powershell
procurement-agent-score outputs/proposals/pressure-sensor-demo.json --required-field supply_voltage --required-field output_signal
```

The scorer is an offline quality check only. It is not used by `POST /proposals`.

## Eval Fixtures

Example orchestrator request:

- `examples/pressure_sensor_request.json`

Category probes:

- `evals/fixtures/industrial_pressure_sensor.json`
- `evals/fixtures/lab_balance.json`
- `evals/fixtures/network_switch.json`

## Design Rules

- Do not infer equivalents or substitutions.
- Do not invent order codes, lead times, prices, emails, or compatibility.
- Every material claim must be linked to evidence.
- Specification clashes are reported, not silently solved.
- Manual or datasheet lookup is mandatory for serious candidates.
