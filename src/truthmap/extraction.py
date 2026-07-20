"""Extractor agent — reads the messy free-text fields of a facility record
and produces claims + field-by-field evidence.

Locally this is a deterministic rule-based extractor so the whole pipeline
runs offline. On Databricks the same interface is implemented by an Agent
Bricks extractor agent calling an LLM (see databricks/agents/extractor.md);
the receipts format is identical either way.
"""
from __future__ import annotations

import re
from typing import Optional

from .schema import CAPABILITIES, Evidence

# For each capability, the three independent evidence sources and the
# vocabulary that counts as corroboration in each one. Deliberately includes
# synonyms/misspellings because the dataset is messy by design.
EVIDENCE_VOCAB = {
    "ICU": {
        "procedure_match": ["ventilator-supported care", "critical care", "intensive care",
                            "life support", "invasive ventilation"],
        "staff_match": ["intensivist", "critical care specialist", "icu nurse", "anesthesiologist"],
        "equipment_match": ["ventilator", "ventilators", "multipara monitor", "monitors",
                            "defibrillator", "infusion pump", "icu beds"],
    },
    "MATERNITY": {
        "procedure_match": ["normal delivery", "c-section", "caesarean", "cesarean",
                            "obstetric care", "antenatal", "deliveries conducted"],
        "staff_match": ["obstetrician", "gynecologist", "gynaecologist", "midwife", "midwives"],
        "equipment_match": ["labour room", "labor room", "delivery table", "fetal doppler",
                            "incubator", "warmer"],
    },
    "ONCOLOGY": {
        "procedure_match": ["chemotherapy", "chemo therapy", "radiotherapy", "radiation therapy",
                            "tumor board", "cancer treatment"],
        "staff_match": ["oncologist", "onco surgeon", "radiotherapist", "radiation oncologist"],
        "equipment_match": ["linear accelerator", "linac", "brachytherapy", "chemo daycare",
                            "cobalt unit"],
    },
    "ADVANCED_SURGERY": {
        "procedure_match": ["laparoscopic", "laparoscopy", "major surgeries", "surgical procedures",
                            "orthopedic surgery", "neurosurgery", "appendectomy", "hernia repair"],
        "staff_match": ["surgeon", "anesthesiologist", "anaesthetist", "anesthetist", "ot nurse"],
        "equipment_match": ["operation theatre", "operating theater", "ot table", "anesthesia workstation",
                            "c-arm", "cautery"],
    },
    "EMERGENCY": {
        "procedure_match": ["trauma care", "emergency care", "casualty services", "24x7 emergency",
                            "resuscitation"],
        "staff_match": ["emergency physician", "casualty medical officer", "cmo on duty",
                        "duty doctor 24"],
        "equipment_match": ["ambulance", "crash cart", "defibrillator", "triage area", "oxygen supply"],
    },
}

# What a facility *says* it offers, per capability (claims live in services_text)
CLAIM_VOCAB = {
    "ICU": ["icu", "intensive care", "critical care unit"],
    "MATERNITY": ["maternity", "obstetrics", "delivery services", "mother and child"],
    "ONCOLOGY": ["oncology", "cancer care", "cancer centre", "cancer center"],
    "ADVANCED_SURGERY": ["advanced surgery", "surgical", "surgery department", "multi-specialty surgery"],
    "EMERGENCY": ["emergency", "casualty", "trauma centre", "trauma center"],
}

# Which raw field each evidence source reads
SOURCE_FIELDS = {
    "procedure_match": "procedures_text",
    "staff_match": "staff_text",
    "equipment_match": "equipment_text",
}


# Junk placeholders that mean "no data", not data
JUNK_VALUES = {"", "n/a", "na", "-", "none", "null", "nil", "."}


def field_text(facility: dict, field_name: str) -> str:
    """Raw field value, with junk placeholders normalised to missing."""
    raw = (facility.get(field_name) or "").strip()
    return "" if raw.lower() in JUNK_VALUES else raw


def _find_snippet(text: str, terms: list[str]) -> Optional[str]:
    """Return the sentence containing the first matching term, or None."""
    low = text.lower()
    for term in terms:
        idx = low.find(term)
        if idx >= 0:
            # cut the surrounding sentence for the receipt
            start = max(low.rfind(".", 0, idx), low.rfind(";", 0, idx), low.rfind("\n", 0, idx)) + 1
            end_candidates = [p for p in (low.find(".", idx), low.find(";", idx), low.find("\n", idx)) if p != -1]
            end = min(end_candidates) if end_candidates else len(text)
            return "..." + text[start:end].strip() + "..."
    return None


def extract_claim(facility: dict, capability: str) -> tuple[bool, Optional[str]]:
    """Does the facility *claim* this capability? Returns (claimed, claim_snippet)."""
    services = field_text(facility, "services_text")
    if not services:
        return False, None
    snippet = _find_snippet(services, CLAIM_VOCAB[capability])
    return snippet is not None, snippet


def extract_evidence(facility: dict, capability: str) -> dict[str, Evidence]:
    """Check the three independent sources for corroborating evidence.

    found=None means the source field is empty/missing — that is *absence of
    data*, not evidence of absence, and it feeds the NO-CALL logic downstream.
    """
    out: dict[str, Evidence] = {}
    vocab = EVIDENCE_VOCAB[capability]
    for source, terms in vocab.items():
        field_name = SOURCE_FIELDS[source]
        raw = field_text(facility, field_name)
        if not raw:
            out[source] = Evidence(found=None, source_text=None, source_field=field_name)
            continue
        snippet = _find_snippet(raw, terms)
        out[source] = Evidence(found=snippet is not None, source_text=snippet, source_field=field_name)
    return out
