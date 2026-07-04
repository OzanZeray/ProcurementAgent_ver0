# Procurement Research Agent Implementation Guide

This guide is the English map for the code. Every module, class, function, and important variable starts here, then appears in `src/procurement_agent`.

## 1. Project Tree

- `pyproject.toml`
  - Defines package metadata, runtime dependencies, optional development dependencies, and command entry points.
- `.env.example`
  - Lists required and optional environment variables.
- `.gitignore`
  - Keeps local environment files, caches, and generated proposal artifacts out of version control.
- `src/procurement_agent/__init__.py`
  - Exposes the project version.
- `src/procurement_agent/config.py`
  - Defines runtime settings loaded from environment variables.
- `src/procurement_agent/schemas.py`
  - Defines the strict request, evidence, candidate, conflict, and proposal data contracts.
- `src/procurement_agent/prompts.py`
  - Defines the procurement agent instruction text.
- `src/procurement_agent/requirements.py`
  - Defines conservative markdown requirement parsing used as a fallback.
- `src/procurement_agent/ranking.py`
  - Defines optional offline scoring/comparison helpers; not used in runtime agent output.
- `src/procurement_agent/storage.py`
  - Saves final proposal artifacts for auditability.
- `src/procurement_agent/evals.py`
  - Scores saved proposal JSON against procurement quality gates.
- `src/procurement_agent/score_cli.py`
  - Defines a command-line scorer for saved proposal artifacts.
- `src/procurement_agent/agent.py`
  - Builds and runs the OpenAI Agents SDK procurement agent.
- `src/procurement_agent/api.py`
  - Exposes the synchronous HTTP API that an orchestrator can call.
- `src/procurement_agent/tools/__init__.py`
  - Exports local tool functions.
- `src/procurement_agent/tools/evidence_store.py`
  - Defines local tools for recording requirements, vendor evidence, manual evidence, and conflicts.
- `src/procurement_agent/tools/web_reader.py`
  - Defines a vendor-page reader and relevant-link extractor.
- `src/procurement_agent/tools/browser_navigator.py`
  - Defines a Playwright browser renderer for JavaScript-heavy vendor pages.
- `src/procurement_agent/tools/pdf_reader.py`
  - Defines a PDF manual and datasheet text extractor.
- `tests/test_ranking.py`
  - Tests optional offline comparison helpers without calling OpenAI.
- `examples/pressure_sensor_request.json`
  - Provides a ready-to-send orchestrator request.
- `evals/fixtures/*.json`
  - Defines procurement category probes and human-readable acceptance checks.
- `README.md`
  - Explains how to run the service and call the API.

## 2. Data Contracts

- `ProcurementRequest`
  - `request_id`: Optional external correlation ID from the orchestrator.
  - `markdown_requirements`: The raw markdown text supplied by the orchestrator.
  - `minimum_vendor_count`: Number of vendors to research; defaults to `5`.
  - `allow_inferred_equivalents`: Must remain `False` for this project.
  - `required_fields`: Optional exact fields that must be present before a product can be considered compliant.
  - `preferred_regions`: Optional purchasing or shipping regions.
  - `currency_preferences`: Optional currencies in priority order.

- `NormalizedRequirement`
  - `name`: Human readable requirement name.
  - `value`: Exact value requested by the user.
  - `unit`: Optional unit such as `V`, `mm`, `kg`, or `Hz`.
  - `is_hard_requirement`: Whether the field is mandatory for compliance.
  - `source_text`: Original text fragment that created the requirement.

- `Evidence`
  - `evidence_id`: Stable evidence identifier.
  - `source_type`: One of `vendor_page`, `manual`, `datasheet`, `catalog`, `distributor_page`, `email`, or `other`.
  - `url`: Source URL when available.
  - `title`: Source title.
  - `quote`: Short supporting quote or extracted text.
  - `page_number`: PDF page number when available.
  - `retrieved_at`: UTC timestamp.

- `VendorCandidate`
  - `vendor_name`: Vendor or distributor name.
  - `vendor_email`: Contact email when available.
  - `vendor_phone`: Contact phone when available.
  - `vendor_website`: Vendor website URL.
  - `product_name`: Exact product name.
  - `manufacturer_name`: Manufacturer name when different from vendor.
  - `order_code`: Exact order code or SKU.
  - `price`: Numeric price when available.
  - `currency`: ISO-like currency label when available.
  - `lead_time`: Lead time text as stated by source.
  - `product_url`: Product page URL.
  - `manual_url`: Manual or datasheet URL.
  - `extracted_specifications`: Exact extracted specs by field name.
  - `evidence_ids`: Evidence references supporting this candidate.
  - `compliance_status`: `compliant`, `non_compliant`, or `unknown`.
  - `missing_required_fields`: Required fields not found in evidence.
- `score`: Agent-provided score field when available; runtime does not recompute it.

- `SpecificationConflict`
  - `field_name`: Requirement or specification that clashes.
  - `requested_value`: Value requested by the user.
  - `found_value`: Value found in vendor or manual evidence.
  - `candidate_order_code`: Product order code involved.
  - `evidence_id`: Evidence item that supports the found value.
  - `note`: Human-readable clash explanation.

- `ProcurementProposal`
  - `request_id`: Echoed request ID.
  - `normalized_requirements`: Requirements extracted from markdown.
  - `researched_vendor_count`: Number of distinct vendors checked.
  - `candidates`: Ranked candidate list.
  - `recommended_candidate`: Best compliant exact-match candidate, if any.
  - `conflicts`: Specification clashes found during research.
  - `evidence`: Evidence records used by the proposal.
  - `human_review_required`: Whether a person should review before ordering.
  - `review_reasons`: Short reasons for human review.

## 3. Functions And Variables

### `config.py`

- `Settings`
  - `openai_model`: Model used by the procurement agent.
  - `service_name`: API title.
  - `default_minimum_vendor_count`: Default vendor count, set to `5`.
  - `request_timeout_seconds`: Maximum service wait time.
  - `max_agent_turns`: Maximum model/tool loop turns allowed for one research run.
  - `enable_hosted_web_search`: Enables OpenAI hosted web search.
  - `enable_artifact_saving`: Enables final proposal JSON persistence.
  - `output_directory`: Directory for saved proposal artifacts.
- `get_settings()`
  - Returns cached settings.

### `prompts.py`

- `PROCUREMENT_AGENT_INSTRUCTIONS`
  - Full instruction block that enforces exact matching, mandatory manuals/datasheets, 5-vendor minimum, and conflict reporting.

### `ranking.py`

These helpers are for offline analysis/tests only. Runtime proposal generation does not call them.

- `normalize_spec_value(value)`
  - Converts a value to a lowercase comparison string without inventing missing data.
- `find_missing_required_fields(candidate, required_fields)`
  - Returns required fields absent from a candidate.
- `detect_specification_conflicts(candidate, requirements, evidence_by_id)`
  - Compares exact hard requirements against extracted candidate specs and returns conflicts.
- `score_candidate(candidate)`
  - Assigns a deterministic score using compliance, evidence, price availability, lead time availability, and contact availability.
- `rank_candidates(candidates, required_fields)`
  - Updates missing fields and scores, then returns candidates sorted best first.
- `choose_recommended_candidate(candidates)`
  - Returns the highest-ranked compliant exact-match candidate, or `None`.

### `requirements.py`

- `normalize_requirement_name(raw_name)`
  - Converts markdown labels into stable snake-case requirement names.
- `parse_markdown_requirements(request)`
  - Conservatively extracts hard requirements from markdown lines.

### `tools/evidence_store.py`

- `record_vendor_evidence(...)`
  - Agents SDK function tool that returns a validated `Evidence` object for vendor pages, datasheets, and manuals.
- `record_specification_conflict(...)`
  - Agents SDK function tool that returns a validated `SpecificationConflict` object.

### `tools/web_reader.py`

- `fetch_vendor_page(url, max_characters)`
  - Agents SDK function tool that fetches a vendor page, extracts readable text, and returns likely manual, datasheet, contact, price, and catalog links.

### `tools/browser_navigator.py`

- `render_vendor_page_with_browser(url, wait_milliseconds, screenshot_path, max_characters)`
  - Agents SDK function tool that renders JavaScript-heavy vendor pages with Playwright, extracts visible text, and optionally saves a screenshot.

### `tools/pdf_reader.py`

- `extract_pdf_text_from_url(url, max_pages, max_characters_per_page)`
  - Agents SDK function tool that downloads a PDF manual or datasheet and extracts page text.

### `storage.py`

- `safe_artifact_stem(request_id)`
  - Converts request IDs into safe file names.
- `save_proposal_artifact(proposal, settings)`
  - Saves the final proposal JSON into the configured output directory.

### `evals.py`

- `ProposalScore`
  - Stores pass/fail, numeric score, individual checks, and notes.
- `score_procurement_proposal(proposal, required_fields, minimum_vendor_count)`
  - Scores a completed proposal against vendor-count, order-code, manual, compliance, required-field, and conflict-reporting checks.
- `score_proposal_file(proposal_path, required_fields, minimum_vendor_count)`
  - Loads and scores a saved proposal artifact.

### `agent.py`

- `build_procurement_agent(settings)`
  - Creates the OpenAI Agents SDK agent with hosted web search and local evidence tools.
- `run_procurement_research(request, settings)`
  - Runs the agent and returns a validated `ProcurementProposal`.
- `normalize_agent_proposal(proposal, request)`
  - Fills request metadata and fallback normalized requirements only. It does not rank, recommend, or add conflicts.

### `api.py`

- `app`
  - FastAPI application.
- `health()`
  - Returns service health metadata.
- `create_procurement_proposal(request)`
  - Synchronous orchestrator-facing endpoint that returns the final proposal.

## 4. Behavioral Rules

- Search openly across vendor and distributor websites.
- Research at least `minimum_vendor_count` distinct vendors; default is `5`.
- Manual or datasheet lookup is mandatory for each serious candidate.
- Device specification extraction is mandatory for every serious candidate.
- Do not infer substitutes, equivalents, compatible options, or missing order codes.
- If a product clashes with a requirement, record the clash instead of resolving it silently.
- Price, currency, lead time, vendor contact, order code, and URLs must be sourced from evidence or left unknown.
- The orchestrator receives one synchronous response with structured JSON.

## 5. Build TODO

- [x] Create the implementation guide and module tree.
- [x] Create package metadata and environment template.
- [x] Define strict Pydantic schemas.
- [x] Define optional offline ranking and conflict helper tests.
- [x] Define agent instructions and construction.
- [x] Define FastAPI endpoint for synchronous orchestrator calls.
- [x] Add tests for optional offline helper logic.
- [x] Install dependencies in the current Python environment.
- [x] Run unit tests with dependencies installed.
- [x] Add real URL/browser/PDF extraction tools behind the function-tool interfaces.
- [x] Add persistent proposal storage for auditability.
- [x] Add procurement eval fixtures across product categories.
- [x] Add automated scoring for completed proposal JSON outputs.
