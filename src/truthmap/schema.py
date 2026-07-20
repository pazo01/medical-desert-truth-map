"""Trust record schema — the frozen data contract from the plan (section 5).

Every facility x capability pair is normalised into a TrustRecord:
the claimed capability, the field-by-field evidence, the corroboration
score with its confidence interval, and one of the four states.
"""
from __future__ import annotations

import dataclasses
from dataclasses import dataclass, field
from typing import Optional

# The four states of the map (plan, section 2)
VERIFIED = "VERIFIED"                  # GREEN  — claim + concordant evidence on multiple fields
UNVERIFIED_CLAIM = "UNVERIFIED_CLAIM"  # YELLOW — claimed but no supporting evidence
DATA_DESERT = "DATA_DESERT"            # GREY   — we don't know: missing data, NO-CALL
MEDICAL_DESERT = "MEDICAL_DESERT"      # RED    — enough evidence the capability is truly absent

STATES = (VERIFIED, UNVERIFIED_CLAIM, DATA_DESERT, MEDICAL_DESERT)

# Capabilities an NGO planner can query (plan, section 2: "ICU, maternità, oncologia...")
CAPABILITIES = ("ICU", "MATERNITY", "ONCOLOGY", "ADVANCED_SURGERY", "EMERGENCY")

# The three independent evidence sources used for triangulation (plan, section 3)
EVIDENCE_SOURCES = ("procedure_match", "staff_match", "equipment_match")


@dataclass
class Evidence:
    found: Optional[bool]          # True/False, or None when the source field is missing
    source_text: Optional[str]     # the exact sentence that produced the score ("the receipt")
    source_field: str = ""


@dataclass
class TrustRecord:
    facility_id: str
    facility_name: str
    pin_code: str
    zone: str                      # 3-digit PIN prefix used as the map zone
    claimed_capability: str
    claimed: bool
    evidence: dict = field(default_factory=dict)   # source -> Evidence
    corroboration_score: float = 0.0
    confidence_interval: tuple = (0.0, 1.0)
    state: str = DATA_DESERT
    no_call: bool = False
    trace_ref: str = ""

    def to_dict(self) -> dict:
        d = dataclasses.asdict(self)
        d["confidence_interval"] = [round(self.confidence_interval[0], 2),
                                    round(self.confidence_interval[1], 2)]
        d["corroboration_score"] = round(self.corroboration_score, 2)
        return d
