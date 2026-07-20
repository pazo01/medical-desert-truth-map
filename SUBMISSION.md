# Submission — Data Legend (Challenge 04)

**Track:** Medical Desert Planner
**Live app:** https://medical-desert-truth-map-7474657055817774.aws.databricksapps.com/
(Databricks Free Edition — requires Databricks login to view)

## What it does
Turns 10,088 messy Virtue Foundation facility records into a 4-state **truth map** of India:
🟢 VERIFIED · 🟡 UNVERIFIED CLAIM · ⚪ DATA DESERT (NO-CALL) · 🔴 MEDICAL DESERT.
Every verdict shows its receipts (the exact source sentence) and the app says **NO-CALL** when
data is missing instead of faking a medical desert.

## How requirements are met

| Brief requirement | Where |
|---|---|
| Evidence Engine (row-level citations) | Receipts panel: verbatim quote per evidence field |
| Trust Scorer (confidence, not keywords) | `truthmap/triangulation.py`: corroboration across 3 fields + Wilson 95% CI |
| Planner's Workflow + persistence | Live Streamlit app; scenarios persist to `scenarios.json` across sessions |
| Live on Free Edition | Deployed Databricks App |
| Submit Git repo + live app | this repo + URL above |

### Stretch goals
- **Agentic Traceability (MLflow 3):** 300 traces extractor→validator→scorer, table `trust_trace_refs`, experiment `mdtm-tracing`.
- **Dynamic Crisis Mapping:** India map by PIN separating "no hospitals" (red) from "we don't know" (grey).
- **Real-Impact (Areas of Research):** we directly answer all three — Confidence Scoring (Wilson CIs), Claims vs Evidence (corroboration), Data Desert Problem (NO-CALL).
- **Vector Search:** endpoint `mdtm_vs` + delta-sync index `facilities_real_idx` on `facilities_real` (10,088 docs, `databricks-gte-large-en`).

## Databricks artifacts (in the workspace)
- Tables: `workspace.default.trust_records_real` (50,440 rows), `trust_trace_refs`, `facilities_real`
- Shared catalog: `databricks_virtue_foundation_dataset_dais_2026` (Marketplace)
- App source: `/Workspace/Users/<you>/medical-desert-truth-map/` (`streamlit_app.py`, `real_data.json`, `truthmap/`)

## Repo layout
```
databricks/        # deployable app: streamlit_app.py, app.yaml, requirements.txt, truthmap/, agents/
src/truthmap/      # engine (schema, extraction, triangulation, receipts) + tests
app/               # local demo (stdlib server + SVG map) for offline backup
tests/             # 12 unit tests for the engine
PITCH.md           # 1-min pitch + 2-min demo script
DEPLOY_DATABRICKS.md  # local→Databricks component map
```

## Run locally
```bash
cd src && python -m truthmap.pipeline          # generate synthetic 10k + triangulate
python tests/test_truthmap.py                  # 12 tests
cd .. && python app/server.py 8765             # local demo at http://localhost:8765
```

## Key tradeoff (for the 1-min demo)
We prefer an honest NO-CALL to a false red. A wrong referral is not a failed query —
it is a family that drove six hours for nothing.
