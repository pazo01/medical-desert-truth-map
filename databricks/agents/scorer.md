# Agent 3 — Scorer (deterministic, no LLM)

**Role:** triangulation — turn validated evidence into the 4-state trust record.
This agent is pure code (`truthmap/triangulation.py`) so scores are reproducible and
auditable; the LLM never decides the state.

Rule of the four states (facility level):
- claimed + >=2 concordant sources        -> VERIFIED (green)
- claimed + <2 checkable sources          -> DATA_DESERT + NO-CALL (grey)
- claimed + 0-1 confirmations             -> UNVERIFIED_CLAIM (yellow)
- not claimed + >=2 confirmations         -> VERIFIED (under-reporting)
- not claimed + data present              -> MEDICAL_DESERT (red)
- nothing claimed, nothing checkable      -> DATA_DESERT + NO-CALL

Corroboration score = confirmations / checkable sources, with a Wilson 95% interval.
NO-CALL also fires when the interval is too wide to make a hard call on thin data.

Zone level: any VERIFIED facility -> green; >=5% unbacked claims -> yellow;
low coverage or <3 facilities -> grey NO-CALL; otherwise red.

Every step is logged as an MLflow 3 trace; `trace_ref` in the trust record points to the
run so the UI can show the receipt chain (extractor quote -> validator checks -> score).
