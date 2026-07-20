# Deploy on Databricks Free Edition — component map and steps

Every piece of the local engine has a 1:1 equivalent in the Databricks stack required by the
challenge. The engine (`src/truthmap/`) ports over unchanged; only the data source and the
persistence/observability wrappers differ.

## Component map

| Local (this repo) | Databricks (submission) | Criterion it covers |
|---|---|---|
| `dataset.generate()` (synthetic) | Real 10k dataset from the Marketplace, read as a **Delta** table | — |
| `extraction.py` (rule-based) | Same interface; **Agent Bricks** extractor prompt in `databricks/agents/extractor.md` (LLM optional) | Technical Execution |
| — | **Agent Bricks** validator prompt (`databricks/agents/validator.md`), self-correction | Technical Execution |
| `triangulation.py` | Identical: deterministic scorer (`databricks/agents/scorer.md`) — the LLM never decides the state | Evidence & Trust |
| `receipts.py` (local JSON) | **MLflow 3 Tracing**: each score logs the extractor→validator→scorer chain; `trace_ref` = `mlflow://trace/...` | Evidence & Trust |
| linear scan over records | **Mosaic AI Vector Search** index over the 10k records (semantic planner queries) | Technical Execution |
| in-memory scenarios | **Lakebase-ready** persistence: `scenarios.json` (notes/scenarios survive the session) | Product Judgment |
| `app/server.py` + `index.html` | **Databricks Apps**: `databricks/streamlit_app.py` + `app.yaml` | Live submission |

## Steps (as actually executed)

1. **Setup** — Create a Free Edition account and workspace. Install the Virtue Foundation
   India 10k dataset from the **Marketplace** (shared catalog
   `databricks_virtue_foundation_dataset_dais_2026`). The trust-record schema
   (`src/truthmap/schema.py`) is frozen. *(OpenAI is optional; if used, store the key as a
   Databricks secret — never in code. The pipeline runs fully without it.)*
2. **Extraction + real pipeline** — Normalise the real `facilities` table (capability = claims;
   procedure / equipment / specialties = the three independent evidence fields), then run
   `truthmap.triangulation` over it → table `trust_records_real` (50,440 rows).
3. **Geography** — Join with the India PIN-code directory (use `try_cast` — ~12,600 lat/lon
   values are `NA`) to place each zone → `real_data.json` consumed by the app.
4. **MLflow tracing** — Wrap extractor/validator/scorer with `@mlflow.trace` / `mlflow.start_span`;
   write the trace id into `trust_trace_refs.trace_ref` (experiment `mdtm-tracing`).
5. **Vector Search** — Create table `facilities_real` (with Change Data Feed), endpoint `mdtm_vs`,
   and delta-sync index `facilities_real_idx` (`databricks-gte-large-en` embeddings).
6. **App** — Deploy `databricks/` as a Databricks App (Streamlit). It reads `real_data.json`
   (falls back to synthetic if absent) and persists planning scenarios to `scenarios.json`.
7. **Killer demo (capability ICU)** — Real twin zones: **Pathankot (145)** — medical desert (RED,
   good coverage, zero verified ICU) — vs **West Garo Hills (794)** — data desert (GREY, NO-CALL).
   Same empty map, opposite decision.
8. **Pitch** — 1 minute: *user* (NGO planner), *workflow* (capability → 4-state map → receipts →
   scenario), *tradeoff* (NO-CALL: we'd rather say "we don't know" than raise a false red).

## Risks and mitigations

- **Databricks learning curve / Free Edition instability** — the whole engine also runs offline
  from this repo (`app/`), so the demo never dies; keep a screen recording of the flow as backup.
- **Dirty data** — the extractor treats fields as noisy claims (`found=None` for junk), so a
  missing field never becomes evidence of absence. Don't clean it — triangulate it.
- **Sparse regions** — the NO-CALL rule keeps a data desert from being reported as a medical
  desert, which is exactly the "Data Desert Problem" the brief asks to solve.
