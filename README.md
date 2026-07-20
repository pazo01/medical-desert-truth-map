# 🩺 Medical Desert Truth Map

**Hack-Nation · Challenge 04 — Data Legend (Databricks) · Track: Medical Desert Planner**

The trust layer for Indian healthcare. It turns **10,088 messy Virtue Foundation facility
records** into a **truth map** that, for every region, tells whether a capability
(ICU, maternity, oncology, advanced surgery, emergency) is **verified**, **merely claimed**,
**unknown because data is missing** (an honest NO-CALL), or a **confirmed medical desert** —
always showing the evidence behind the verdict.

> The core idea: stop a region with sparse data from looking like a **medical desert** when
> it is only a **data desert**. A wrong referral is not a failed query — it is a family that
> drove six hours for nothing.

**Live app (Databricks Free Edition):**
https://medical-desert-truth-map-7474657055817774.aws.databricksapps.com/
*(requires a Databricks login to view)*

## The 4 states

| Color | State | Meaning |
|---|---|---|
| 🟢 | `VERIFIED` | The facility claims the capability and ≥2 independent fields corroborate it |
| 🟡 | `UNVERIFIED_CLAIM` | Claimed, but nothing in the rest of the record backs it up |
| ⚪ | `DATA_DESERT` | We don't know: data is missing → **NO-CALL** |
| 🔴 | `MEDICAL_DESERT` | Good data coverage and zero verified capability: a confirmed gap |

## The engine: triangulation

No keyword matching. Trust is **corroboration across independent fields** — procedure lists,
staff/specialties, equipment logs. The score is the proportion of corroborating fields, wrapped
in a **Wilson 95% confidence interval**; an interval too wide forces a NO-CALL. Every score
carries its **receipt**: the extractor → validator → scorer chain with the exact source
sentence that produced it. See [`src/truthmap/triangulation.py`](src/truthmap/triangulation.py).

## What runs on Databricks (the submission)

- **Live Databricks App** (Streamlit) on Free Edition — the 4-state India map, receipts panel,
  and planning scenarios that **persist across sessions**.
- **Real dataset**: the Virtue Foundation India 10k dataset from the Databricks Marketplace →
  `trust_records_real` (50,440 rows) + geography from the India PIN-code directory.
- **MLflow 3 tracing**: 300 traces of extractor → validator → scorer (experiment `mdtm-tracing`,
  table `trust_trace_refs`) — agentic traceability with receipts at every step.
- **Mosaic AI Vector Search**: endpoint `mdtm_vs` + delta-sync index `facilities_real_idx`
  over 10,088 facility documents (`databricks-gte-large-en` embeddings).

Killer demo (capability **ICU**): compare **Pathankot (145)** — 🔴 red, good data coverage,
zero verified ICU, a confirmed gap — with **West Garo Hills (794)** — ⚪ grey, NO-CALL: the same
empty map, the opposite decision. Red says "send the mobile ICU here"; grey says "survey it,
don't skip it."

## How the challenge requirements are met

| Requirement | Where |
|---|---|
| Evidence Engine (row-level citations) | Receipts panel: verbatim source sentence per evidence field |
| Trust Scorer (confidence, not keywords) | Corroboration across 3 fields + Wilson 95% CI |
| Planner's Workflow + persistence | Live Streamlit app; scenarios persist to `scenarios.json` |
| Live on Free Edition | Deployed Databricks App |
| Stretch: Agentic Traceability | MLflow 3 tracing (`mdtm-tracing`, `trust_trace_refs`) |
| Stretch: Dynamic Crisis Mapping | India map by PIN, separating "no hospitals" from "we don't know" |
| Stretch: Real-Impact (Areas of Research) | Confidence Scoring (Wilson CIs), Claims vs Evidence, Data Desert Problem — all three |

## Quickstart — local demo (stdlib only, nothing to install)

The engine is pure Python and runs offline. Locally it uses a **synthetic** stand-in dataset
(same shape of mess as the real one — missing fields, `N/A` junk, overclaims, synonyms) so the
whole pipeline and UI can be exercised without Databricks. On Databricks, `dataset.generate()`
is replaced by the real Delta table and nothing else changes.

```bash
cd src && python -m truthmap.pipeline          # generate 10k synthetic records + triangulate (~2s)
cd .. && python app/server.py 8765             # then open http://localhost:8765
python tests/test_truthmap.py                  # 12 engine unit tests
```

## Repository layout

```
databricks/            the deployable app: streamlit_app.py, app.yaml, requirements.txt,
                       truthmap/ (engine copy), agents/ (Agent Bricks prompts + official prompts)
src/truthmap/          engine (frozen schema, extraction, triangulation, receipts)
app/                   local demo: stdlib server + 4-color SVG map UI (offline backup)
tests/                 engine unit tests
PITCH.md               1-minute pitch + 2-minute demo script
SUBMISSION.md          submission summary (requirements → where they are met)
DEPLOY_DATABRICKS.md   1:1 map of local components → Databricks stack, with steps
```

## Key tradeoff

We prefer an honest NO-CALL to a false red. Separating a data desert from a medical desert is
the whole point — because the cost of getting it wrong is measured in lives, twice: resources
wasted where hospitals already exist, and none sent where the data never arrived.
