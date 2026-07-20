"""Medical Desert Truth Map - Databricks Apps (Streamlit). Dati reali se presenti."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

STATE_COLOR = {"VERIFIED": "#2e9e5b", "UNVERIFIED_CLAIM": "#e0a72e",
               "DATA_DESERT": "#8a8f98", "MEDICAL_DESERT": "#d84a4a"}
STATE_LABEL = {"VERIFIED": "Verified", "UNVERIFIED_CLAIM": "Unverified claim",
               "DATA_DESERT": "Data desert (NO-CALL)", "MEDICAL_DESERT": "Medical desert"}
CAPS = ["ICU", "MATERNITY", "ONCOLOGY", "ADVANCED_SURGERY", "EMERGENCY"]
ORD = {"VERIFIED": 0, "UNVERIFIED_CLAIM": 1, "DATA_DESERT": 2, "MEDICAL_DESERT": 3}
EV_NAMES = [("claim", "Claim"), ("procedure_match", "Procedures"),
            ("staff_match", "Staff/specialties"), ("equipment_match", "Equipment")]

st.set_page_config(page_title="Medical Desert Truth Map", layout="wide")

# Persistenza scenari: file JSON condiviso tra sessioni e utenti (Lakebase-ready).
import os as _os
import tempfile as _tmp

def _scen_path():
    p = HERE / "scenarios.json"
    try:
        p.touch(exist_ok=True)
        return p
    except OSError:
        return Path(_tmp.gettempdir()) / "mdtm_scenarios.json"

SCEN_FILE = _scen_path()

def load_scenarios():
    try:
        return json.loads(SCEN_FILE.read_text() or "[]")
    except Exception:
        return []

def save_scenario(entry):
    lst = load_scenarios()
    lst.append(entry)
    try:
        SCEN_FILE.write_text(json.dumps(lst))
    except Exception:
        pass
    return lst


@st.cache_data(show_spinner="Loading trust map...")
def load():
    rd = HERE / "real_data.json"
    if rd.exists():
        data = json.loads(rd.read_text())
        return data["zones"], data["receipts"], True
    from collections import defaultdict
    from truthmap import dataset, triangulation
    facs = dataset.generate(10000)
    byzc = defaultdict(list)
    for f in facs:
        for cap in CAPS:
            byzc[(str(f["pin_code"])[:3], cap)].append(triangulation.score_facility(f, cap))
    zones, receipts = {}, {}
    for z, meta in dataset.ZONES.items():
        city, state, lat, lon, _a = meta
        caps = {}
        for cap in CAPS:
            lst = byzc.get((z, cap), [])
            caps[cap] = triangulation.zone_state(lst)
            top = sorted(lst, key=lambda r: (ORD[r.state], -r.corroboration_score))[:8]
            receipts[z + "|" + cap] = [{
                "n": r.facility_name, "st": r.state,
                "sc": round(r.corroboration_score, 2),
                "ci": [round(r.confidence_interval[0], 2), round(r.confidence_interval[1], 2)],
                "nc": bool(r.no_call),
                "ev": {k: {"f": v.found, "q": (v.source_text or "")}
                       for k, v in r.evidence.items()},
            } for r in top]
        zones[z] = {"city": city, "state": state, "lat": lat, "lon": lon,
                    "capabilities": caps}
    return zones, receipts, False


zones, receipts, is_real = load()

st.title("Medical Desert Truth Map")
src = "REAL Virtue Foundation dataset" if is_real else "synthetic demo data"
st.caption("Trust layer for Indian healthcare (" + src + ") - every verdict shows "
           "its receipts, and says NO-CALL when the data cannot support a call.")

cap = st.sidebar.radio("Capability", CAPS, format_func=lambda c: c.replace("_", " "))
query = st.sidebar.text_input("Search PIN prefix / district")

rows = []
for z, d in zones.items():
    s = d["capabilities"][cap]
    if query and not (z.startswith(query) or query.lower() in (d["city"] or "").lower()):
        continue
    if d.get("lat") is None or d.get("lon") is None:
        continue
    rows.append({"zone": z, "city": d["city"], "lat": d["lat"], "lon": d["lon"],
                 "state": STATE_LABEL[s["state"]],
                 "facilities": s["n_facilities"], "verified": s["n_verified"],
                 "data coverage": s["data_coverage"]})
df = pd.DataFrame(rows)

left, right = st.columns([1.2, 1])
with left:
    if len(df):
        fig = px.scatter_geo(
            df, lat="lat", lon="lon", color="state",
            color_discrete_map={STATE_LABEL[k]: v for k, v in STATE_COLOR.items()},
            size="facilities", hover_name="city",
            hover_data={"zone": True, "verified": True, "data coverage": True,
                        "lat": False, "lon": False},
            scope="asia", center={"lat": 22.5, "lon": 80}, projection="mercator")
        fig.update_geos(lataxis_range=[5, 38], lonaxis_range=[66, 99],
                        bgcolor="rgba(0,0,0,0)", showcountries=True)
        fig.update_layout(height=620, margin=dict(l=0, r=0, t=0, b=0),
                          legend=dict(orientation="h", y=-0.02))
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("No mapped zones for this filter.")

with right:
    all_z = sorted(zones.keys())
    zone_sel = st.selectbox("Inspect zone (PIN prefix)",
                            [z + " - " + (zones[z]["city"] or "") for z in all_z])
    zid = zone_sel.split(" - ")[0]
    zs = zones[zid]["capabilities"][cap]
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Facilities", zs["n_facilities"])
    c2.metric("Verified", zs["n_verified"])
    c3.metric("Unbacked claims", zs["n_unverified_claims"])
    c4.metric("Data coverage", format(zs["data_coverage"], ".0%"))

    if zs["no_call"]:
        st.warning("NO-CALL. Data is missing here, not necessarily hospitals. "
                   "We refuse to call it a medical desert. Survey it, do not skip it.")
    elif zs["state"] == "MEDICAL_DESERT":
        st.error("Confirmed gap: good data coverage and zero verified "
                 + cap.replace("_", " ") + " - a true medical desert.")

    st.subheader("Receipts")
    for rec in receipts.get(zid + "|" + cap, []):
        title = (rec["n"] + " - " + STATE_LABEL[rec["st"]] + " (score "
                 + format(rec["sc"], ".2f") + ", CI " + format(rec["ci"][0], ".2f")
                 + "-" + format(rec["ci"][1], ".2f") + (", NO-CALL" if rec["nc"] else "") + ")")
        with st.expander(title):
            for key, label in EV_NAMES:
                e = rec["ev"].get(key)
                if not e:
                    continue
                if e["f"] is None:
                    st.markdown(":grey[o] **" + label + "** - field missing, cannot check")
                elif e["f"]:
                    st.markdown(":green[v] **" + label + '** - "' + (e["q"] or "") + '"')
                else:
                    st.markdown(":red[x] **" + label + "** - no supporting evidence")

    st.subheader("Planning scenarios (persist across sessions)")
    note = st.text_input("Note", placeholder="e.g. Deploy mobile ICU unit here Q3")
    if st.button("Save scenario") and note:
        save_scenario({"zone": zid, "capability": cap, "note": note})
        st.success("Scenario saved.")
    for s in load_scenarios()[-8:][::-1]:
        st.markdown("- **" + s["zone"] + "xxx - " + s["capability"] + "** - " + s["note"])
