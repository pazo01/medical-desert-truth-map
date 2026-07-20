"""Receipts — the reasoning chain behind every score (agentic traceability).

Locally traces are plain JSON files (local://traces/...). On Databricks the
same steps are logged as MLflow 3 traces and trace_ref becomes mlflow://run/...
The UI only consumes the receipt structure, so the swap is transparent.
"""
from __future__ import annotations

from .schema import TrustRecord


def build_trace(record: TrustRecord) -> dict:
    """Assemble the extractor -> validator -> scorer reasoning chain."""
    steps = []
    claim = record.evidence.get("claim")
    steps.append({
        "agent": "extractor",
        "action": f"read services_text for a '{record.claimed_capability}' claim",
        "matched_text": claim.source_text if claim else None,
        "conclusion": "claimed" if record.claimed else "not claimed",
    })
    for source, ev in record.evidence.items():
        if source == "claim":
            continue
        if ev.found is None:
            concl = "field missing — cannot check (feeds NO-CALL)"
        elif ev.found:
            concl = "corroborates the claim"
        else:
            concl = "no supporting evidence in this field"
        steps.append({
            "agent": "validator",
            "action": f"cross-check {source} in {ev.source_field}",
            "matched_text": ev.source_text,
            "conclusion": concl,
        })
    ci = record.confidence_interval
    steps.append({
        "agent": "scorer",
        "action": "triangulate: corroboration proportion + Wilson 95% CI + 4-state rule",
        "matched_text": None,
        "conclusion": (f"score={record.corroboration_score:.2f}, "
                       f"CI=[{ci[0]:.2f}, {ci[1]:.2f}] -> {record.state}"
                       + (" (NO-CALL)" if record.no_call else "")),
    })
    return {
        "facility_id": record.facility_id,
        "capability": record.claimed_capability,
        "steps": steps,
    }
