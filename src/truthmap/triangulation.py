"""Triangulation engine — confidence as CORROBORATION between independent fields.

This is the original engine from the plan (section 3): instead of a keyword
trust score, each claimed capability is checked against three independent
sources; the corroboration proportion gets a Wilson 95% confidence interval,
and the four-state rule (including the honest NO-CALL) is applied on top.
"""
from __future__ import annotations

import math

from .schema import (DATA_DESERT, MEDICAL_DESERT, UNVERIFIED_CLAIM, VERIFIED,
                     Evidence, TrustRecord)
from . import extraction

Z95 = 1.959964  # z for a 95% interval

# NO-CALL rule: refuse to call a state when fewer than this many sources are
# even checkable, or when the interval is wider than this.
MIN_CHECKABLE_SOURCES = 2
MAX_CI_WIDTH = 0.85


def wilson_interval(successes: int, n: int) -> tuple[float, float]:
    """Wilson score 95% interval for a proportion; (0,1) when n == 0."""
    if n == 0:
        return (0.0, 1.0)
    p = successes / n
    denom = 1 + Z95 ** 2 / n
    center = (p + Z95 ** 2 / (2 * n)) / denom
    half = (Z95 / denom) * math.sqrt(p * (1 - p) / n + Z95 ** 2 / (4 * n ** 2))
    return (max(0.0, center - half), min(1.0, center + half))


def score_facility(facility: dict, capability: str) -> TrustRecord:
    """Run extract -> validate -> score for one facility x capability."""
    claimed, claim_snippet = extraction.extract_claim(facility, capability)
    evidence = extraction.extract_evidence(facility, capability)

    checkable = [e for e in evidence.values() if e.found is not None]
    confirmations = sum(1 for e in checkable if e.found)
    n = len(checkable)

    score = confirmations / n if n else 0.0
    ci = wilson_interval(confirmations, n)
    ci_width = ci[1] - ci[0]

    # Four-state rule (facility level)
    no_call = False
    if claimed:
        if n < MIN_CHECKABLE_SOURCES:
            state, no_call = DATA_DESERT, True          # claimed, but we can't check: NO-CALL
        elif confirmations >= 2:
            state = VERIFIED                            # concordant evidence on multiple fields
        else:
            state = UNVERIFIED_CLAIM                    # says it, record doesn't back it up
    else:
        if n < MIN_CHECKABLE_SOURCES and not extraction.field_text(facility, "services_text"):
            state, no_call = DATA_DESERT, True          # nothing claimed, nothing checkable
        elif confirmations >= 2:
            # evidence without a claim — treat as verified-by-evidence (under-reporting)
            state = VERIFIED
        else:
            state = MEDICAL_DESERT                      # data present, capability absent here
    if ci_width > MAX_CI_WIDTH and state in (VERIFIED, MEDICAL_DESERT) and n < 3:
        # interval too wide to make a hard call on thin data
        no_call = True

    rec = TrustRecord(
        facility_id=facility["facility_id"],
        facility_name=facility.get("name", ""),
        pin_code=facility.get("pin_code", ""),
        zone=str(facility.get("pin_code", ""))[:3],
        claimed_capability=capability,
        claimed=claimed,
        evidence={k: v for k, v in evidence.items()},
        corroboration_score=score,
        confidence_interval=ci,
        state=state,
        no_call=no_call,
    )
    # stash the claim receipt alongside the evidence receipts
    rec.evidence["claim"] = Evidence(found=claimed, source_text=claim_snippet,
                                     source_field="services_text")
    return rec


# ---------------------------------------------------------------- zone level

# A zone needs decent coverage before we allow the RED call. Below this,
# absence of green is a data desert, not a medical desert.
MIN_ZONE_FACILITIES = 3
MIN_ZONE_COVERAGE = 0.40

# Unbacked claims are noisy: a zone turns YELLOW only if a meaningful share of
# its facilities claim the capability without evidence (2 outliers out of 100
# facilities are noise, not signal).
MIN_CLAIM_RATIO = 0.05


def zone_state(records: list[TrustRecord]) -> dict:
    """Aggregate facility records of one zone x capability into the map state."""
    n = len(records)
    with_data = [r for r in records
                 if sum(1 for s, e in r.evidence.items() if s != "claim" and e.found is not None) >= 2]
    coverage = len(with_data) / n if n else 0.0

    verified = [r for r in records if r.state == VERIFIED]
    claims = [r for r in records if r.state == UNVERIFIED_CLAIM]

    if verified:
        state, no_call = VERIFIED, False
    elif n and len(claims) / n >= MIN_CLAIM_RATIO:
        state, no_call = UNVERIFIED_CLAIM, False
    elif n < MIN_ZONE_FACILITIES or coverage < MIN_ZONE_COVERAGE:
        state, no_call = DATA_DESERT, True     # honest NO-CALL: missing data, not missing hospitals
    else:
        state, no_call = MEDICAL_DESERT, False # good data, and it says the capability isn't there

    return {
        "state": state,
        "no_call": no_call,
        "n_facilities": n,
        "n_verified": len(verified),
        "n_unverified_claims": len(claims),
        "data_coverage": round(coverage, 2),
    }
