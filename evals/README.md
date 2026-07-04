# Procurement Eval Fixtures

These fixtures are category probes for the procurement agent. They are intentionally written as orchestrator-style requests so they can be sent directly to `POST /proposals` once an `OPENAI_API_KEY` is configured.

The acceptance checks are human-readable for now. The next layer should convert successful proposal JSON into scored metrics such as vendor count, exact order-code presence, manual evidence presence, conflict count, and unsupported-claim count.
