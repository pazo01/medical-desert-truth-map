# Pipeline dati reali (mirror delle celle notebook su Databricks).
# Esegue: normalizzazione dataset Virtue Foundation -> triangolazione ->
# workspace.default.trust_records_real + real_data.json per l'app.
# Le celle equivalenti sono nel notebook "New Notebook 2026-07-19 13:29:28".
import json
import re
import sys
from collections import Counter, defaultdict

ROOT = "/Workspace/Users/elpaso260@gmail.com/medical-desert-truth-map"
sys.path.insert(0, ROOT)
from truthmap import extraction, triangulation  # noqa: E402
from truthmap.schema import CAPABILITIES  # noqa: E402

VF = "databricks_virtue_foundation_dataset_dais_2026.virtue_foundation_dataset"


def decamel(s):
    return re.sub("([a-z])([A-Z])", lambda m: m.group(1) + " " + m.group(2), s or "").lower()


def jl(v):
    if v is None:
        return ""
    if isinstance(v, str):
        return v
    try:
        return ". ".join(str(x) for x in v)
    except TypeError:
        return str(v)


def extend_vocab():
    """Adatta il vocabolario allo schema reale (specialties camelCase, claims in capability)."""
    ev, cv = extraction.EVIDENCE_VOCAB, extraction.CLAIM_VOCAB
    ev["ICU"]["staff_match"] += ["critical care", "anesthesiolog", "emergency medicine"]
    ev["MATERNITY"]["staff_match"] += ["gynecology", "obstetrics"]
    ev["ONCOLOGY"]["staff_match"] += ["oncology", "radiation"]
    ev["ADVANCED_SURGERY"]["staff_match"] += ["surgery", "orthopedic", "anesthesiology"]
    ev["EMERGENCY"]["staff_match"] += ["emergency medicine", "emergency"]
    cv["ICU"] += ["critical care", "intensive care unit", "nicu"]
    cv["MATERNITY"] += ["obstetric", "birthing", "labor ward", "maternity ward"]
    cv["ONCOLOGY"] += ["cancer", "chemotherapy", "radiotherapy"]
    cv["ADVANCED_SURGERY"] += ["surgery", "surgical", "operating theatre"]
    cv["EMERGENCY"] += ["emergency", "trauma"]


def normalize(rows, cols):
    """Mappa lo schema Virtue Foundation sul contratto del motore:
    capability -> claims, procedure/equipment/specialties -> le 3 fonti."""
    norm = []
    for r in rows:
        d = r.asDict()
        pin = str(d.get("address_zipOrPostcode") or "")
        if not re.fullmatch(r"\d{6}", pin):
            pin = ""
        nd = d.get("numberDoctors") if "numberDoctors" in cols else None
        staff = decamel(jl(d.get("specialties")))
        if nd:
            staff = (staff + ". " + str(nd) + " doctors").strip(". ")
        norm.append({
            "facility_id": str(d.get("id") or d.get("name") or len(norm)),
            "name": d.get("name") or "",
            "pin_code": pin,
            "district": d.get("address_city") or "",
            "state": d.get("address_stateOrRegion") or "",
            "services_text": jl(d.get("capability")),
            "procedures_text": jl(d.get("procedure")),
            "staff_text": staff,
            "equipment_text": jl(d.get("equipment")),
        })
    return norm


# Su Databricks (spark disponibile) il flusso completo e':
# extend_vocab(); rows = spark.table(VF + ".facilities").collect()
# norm = normalize(rows, set(rows[0].asDict()))
# recs = [triangulation.score_facility(f, cap) for f in norm for cap in CAPABILITIES]
# -> tabella trust_records_real, join con india_post_pincode_directory per la geografia,
# -> real_data.json (zones + receipts) nella cartella dell'app; vedi il notebook.
