# Medical Desert Truth Map — 1-minute pitch

**User.** An NGO program planner deciding where to send the next mobile ICU, maternity unit
or cancer screening camp in India — working from 10,000 messy, self-reported facility records.

**Problem.** On every existing map, "no data" looks exactly like "no hospital".
That confusion sends money to the wrong districts and skips the ones that only need a survey.

**Workflow (live app).** Pick a capability — say ICU — and the map answers in four colors:
🟢 verified (claim + corroborating evidence), 🟡 claimed but unbacked, ⚪ **data desert — NO-CALL**,
🔴 confirmed medical desert. Click any zone: facility-level receipts show the exact sentence
behind every verdict — extractor → validator → scorer, traced end-to-end with MLflow.
Save the intervention as a planning scenario.

**The engine.** No keyword trust score. Confidence is *corroboration between three independent
fields* — procedures, staff/specialties, equipment — scored deterministically with Wilson 95%
confidence intervals. The LLM extracts; it never decides the state.

**Trade-off we chose.** When evidence is thin, the app refuses to answer: an honest NO-CALL
instead of a false red. We'd rather tell a planner "survey this district" than let a data desert
masquerade as a medical desert — because the cost of that mistake is measured in lives, twice:
resources wasted where hospitals exist, and none sent where data never arrived.

*Built Databricks-native on Free Edition: Marketplace dataset → Delta → triangulation engine →
MLflow 3 traces → Vector Search index → live Databricks App.*

---

## Demo script (2 minutes)

1. **Open the app** (title bar: "REAL Virtue Foundation dataset"). Capability: **ICU**.
2. **The twin zones** (from the pipeline's ROSSE/GRIGIE output — replace with the printed ones):
   - RED zone: high data coverage, zero verified ICU → "this is a real gap; candidate for intervention."
   - GREY zone: facilities exist, fields empty → NO-CALL banner: "we refuse to call it a desert; survey it."
   - Same empty map for both on any other tool — opposite decisions here.
3. **Receipts**: expand one facility — claim quote, ✔/✕ per evidence source, score + CI.
   "Every verdict is auditable down to the sentence — MLflow trace ids in `trust_trace_refs`."
4. **Scenario**: type "Deploy mobile ICU unit Q3", save. "Decisions stay with the data."
5. Close: "Four states instead of two. The honest one is the grey."
