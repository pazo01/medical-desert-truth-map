"""Synthetic stand-in for the hackathon's 10k messy facility dataset.

The real dataset arrives at the hackathon; this generator produces records
with the same *shape of mess* (missing fields, synonyms, unbacked claims,
under-reporting) so the whole pipeline and demo run end-to-end today.
Seeded, so everyone on the team sees the same data.

Zone archetypes are planted on purpose, including the killer-demo twin zones
(plan, section 6): one true medical desert vs one data desert.
"""
from __future__ import annotations

import random

from .schema import CAPABILITIES

# zone -> (city, state, lat, lon, archetype)
# Archetypes: metro (rich data, real capabilities), town (mixed), claimy
# (overclaims, thin evidence), sparse (DATA DESERT: fields mostly missing),
# desert (MEDICAL DESERT: good data, capabilities genuinely absent).
ZONES = {
    "110": ("New Delhi", "Delhi", 28.61, 77.21, "metro"),
    "400": ("Mumbai", "Maharashtra", 19.08, 72.88, "metro"),
    "700": ("Kolkata", "West Bengal", 22.57, 88.36, "metro"),
    "600": ("Chennai", "Tamil Nadu", 13.08, 80.27, "metro"),
    "560": ("Bengaluru", "Karnataka", 12.97, 77.59, "metro"),
    "500": ("Hyderabad", "Telangana", 17.38, 78.49, "metro"),
    "411": ("Pune", "Maharashtra", 18.52, 73.86, "metro"),
    "380": ("Ahmedabad", "Gujarat", 23.02, 72.57, "metro"),
    "302": ("Jaipur", "Rajasthan", 26.91, 75.79, "town"),
    "226": ("Lucknow", "Uttar Pradesh", 26.85, 80.95, "town"),
    "800": ("Patna", "Bihar", 25.59, 85.14, "claimy"),
    "462": ("Bhopal", "Madhya Pradesh", 23.26, 77.41, "town"),
    "160": ("Chandigarh", "Chandigarh", 30.73, 76.78, "town"),
    "143": ("Amritsar", "Punjab", 31.63, 74.87, "town"),
    "221": ("Varanasi", "Uttar Pradesh", 25.32, 82.99, "claimy"),
    "208": ("Kanpur", "Uttar Pradesh", 26.45, 80.33, "town"),
    "440": ("Nagpur", "Maharashtra", 21.15, 79.09, "town"),
    "452": ("Indore", "Madhya Pradesh", 22.72, 75.86, "town"),
    "395": ("Surat", "Gujarat", 21.17, 72.83, "town"),
    "682": ("Kochi", "Kerala", 9.93, 76.27, "metro"),
    "695": ("Thiruvananthapuram", "Kerala", 8.52, 76.94, "town"),
    "641": ("Coimbatore", "Tamil Nadu", 11.02, 76.96, "town"),
    "625": ("Madurai", "Tamil Nadu", 9.93, 78.12, "town"),
    "530": ("Visakhapatnam", "Andhra Pradesh", 17.69, 83.22, "town"),
    "751": ("Bhubaneswar", "Odisha", 20.30, 85.82, "town"),
    "834": ("Ranchi", "Jharkhand", 23.34, 85.31, "claimy"),
    "492": ("Raipur", "Chhattisgarh", 21.25, 81.63, "claimy"),
    "342": ("Jodhpur rural", "Rajasthan", 26.29, 73.02, "desert"),
    "313": ("Udaipur rural", "Rajasthan", 24.58, 73.71, "desert"),
    "282": ("Agra", "Uttar Pradesh", 27.18, 78.02, "town"),
    "248": ("Dehradun", "Uttarakhand", 30.32, 78.03, "town"),
    "171": ("Shimla hills", "Himachal Pradesh", 31.10, 77.17, "sparse"),
    "180": ("Jammu", "J&K", 32.73, 74.87, "town"),
    "190": ("Srinagar", "J&K", 34.08, 74.80, "sparse"),
    "795": ("Imphal", "Manipur", 24.82, 93.94, "sparse"),
    "796": ("Aizawl", "Mizoram", 23.73, 92.72, "sparse"),
    "793": ("Shillong", "Meghalaya", 25.58, 91.89, "sparse"),
    "781": ("Guwahati", "Assam", 26.14, 91.74, "town"),
    "737": ("Gangtok", "Sikkim", 27.33, 88.61, "sparse"),
    "744": ("Port Blair", "Andaman", 11.62, 92.73, "sparse"),
    # ---- the killer-demo twin zones ----
    "345": ("Jaisalmer district", "Rajasthan", 26.92, 70.90, "desert"),   # RED: data ok, no ICU
    "797": ("Ukhrul district", "Manipur", 25.12, 94.36, "sparse"),        # GREY: barely any data
    # boastful: claims everything, evidence for nothing -> YELLOW zone
    "854": ("Purnia district", "Bihar", 25.78, 87.47, "boastful"),
}

FIRST = ["Sai", "Shree", "Apollo", "Care", "Lifeline", "City", "District", "Sanjeevani",
         "Government", "Rural", "Mission", "Holy Cross", "Jeevan", "Arogya", "Nirmal"]
KIND = ["Hospital", "Medical Centre", "Nursing Home", "Clinic", "CHC", "PHC", "Multi-Specialty Hospital"]

PROC_TEXT = {
    "ICU": ["Ventilator-supported care for critical patients", "Round the clock intensive care",
            "invasive ventilation and life support offered"],
    "MATERNITY": ["Normal delivery and C-section performed", "antenatal checkups, caesarean sections",
                  "over 200 deliveries conducted last year"],
    "ONCOLOGY": ["Chemotherapy day-care cycles", "radiation therapy planning", "cancer treatment protocols"],
    "ADVANCED_SURGERY": ["Laparoscopic and open major surgeries", "orthopedic surgery, hernia repair",
                         "neurosurgery on referral basis"],
    "EMERGENCY": ["24x7 emergency and trauma care", "casualty services with resuscitation bay"],
}
STAFF_TEXT = {
    "ICU": ["1 intensivist, 4 ICU nurse staff", "anesthesiologist available on call"],
    "MATERNITY": ["2 obstetrician, 1 gynaecologist, 6 midwives", "obstetrician visits daily"],
    "ONCOLOGY": ["visiting oncologist twice a week", "radiation oncologist on panel"],
    "ADVANCED_SURGERY": ["2 general surgeon, 1 anaesthetist", "surgeon and OT nurse team"],
    "EMERGENCY": ["casualty medical officer 24x7", "emergency physician on duty"],
}
EQUIP_TEXT = {
    "ICU": ["2 ventilators, multipara monitors, defibrillator", "6 ICU beds with infusion pumps"],
    "MATERNITY": ["labour room, delivery table, newborn warmer", "fetal doppler and incubator"],
    "ONCOLOGY": ["chemo daycare chairs", "linear accelerator (LINAC)"],
    "ADVANCED_SURGERY": ["2 operation theatre, C-arm, cautery", "anesthesia workstation, OT table"],
    "EMERGENCY": ["1 ambulance, crash cart, triage area", "oxygen supply and defibrillator"],
}
CLAIM_TEXT = {
    "ICU": "ICU / critical care unit",
    "MATERNITY": "Maternity and obstetrics services",
    "ONCOLOGY": "Oncology - cancer care",
    "ADVANCED_SURGERY": "Advanced surgery department",
    "EMERGENCY": "Emergency casualty services",
}
GENERIC_SERVICES = ["General OPD", "Pharmacy", "Basic lab tests", "X-ray", "Vaccination",
                    "Physiotherapy", "Dental care"]
GENERIC_STAFF = ["2 MBBS duty doctors", "5 staff nurses", "1 lab technician", "pharmacist"]
GENERIC_EQUIP = ["X-ray machine", "basic lab analyser", "ECG machine", "oxygen cylinders"]


def _facility(rng: random.Random, fid: int, zone: str, meta) -> dict:
    city, state, lat, lon, archetype = meta
    caps_real: set[str] = set()
    caps_claimed: set[str] = set()

    if archetype == "metro":
        caps_real = {c for c in CAPABILITIES if rng.random() < 0.55}
        caps_claimed = set(caps_real)
        missing_field_p, overclaim_p = 0.06, 0.05
    elif archetype == "town":
        caps_real = {c for c in CAPABILITIES if rng.random() < 0.30}
        caps_claimed = set(caps_real)
        missing_field_p, overclaim_p = 0.15, 0.12
    elif archetype == "claimy":
        caps_real = {c for c in CAPABILITIES if rng.random() < 0.18}
        caps_claimed = set(caps_real)
        missing_field_p, overclaim_p = 0.20, 0.45
    elif archetype == "sparse":       # data desert: records exist but fields are empty
        caps_real = {c for c in CAPABILITIES if rng.random() < 0.12}
        caps_claimed = {c for c in caps_real if rng.random() < 0.5}
        missing_field_p, overclaim_p = 0.93, 0.03
    elif archetype == "boastful":     # unbacked claims: says everything, shows nothing
        caps_real = set()
        caps_claimed = {c for c in CAPABILITIES if rng.random() < 0.40}
        missing_field_p, overclaim_p = 0.25, 0.0
    else:                             # desert: decent data, capabilities genuinely absent
        caps_real = {c for c in ("EMERGENCY",) if rng.random() < 0.35}
        caps_claimed = set(caps_real)
        missing_field_p, overclaim_p = 0.12, 0.02

    for c in CAPABILITIES:
        if c not in caps_claimed and rng.random() < overclaim_p:
            caps_claimed.add(c)       # overclaim: says it, doesn't have it

    services = [CLAIM_TEXT[c] for c in sorted(caps_claimed)]
    services += rng.sample(GENERIC_SERVICES, k=rng.randint(1, 3))
    procedures = [rng.choice(PROC_TEXT[c]) for c in sorted(caps_real)]
    staff = [rng.choice(STAFF_TEXT[c]) for c in sorted(caps_real)]
    equipment = [rng.choice(EQUIP_TEXT[c]) for c in sorted(caps_real)]
    procedures += rng.sample(GENERIC_SERVICES, k=1)
    staff += rng.sample(GENERIC_STAFF, k=rng.randint(1, 2))
    equipment += rng.sample(GENERIC_EQUIP, k=rng.randint(1, 2))

    def messy(parts: list[str], p_missing: float) -> str:
        if rng.random() < p_missing:
            return rng.choice(["", "", "N/A", "-"])   # missing / junk
        rng.shuffle(parts)
        if rng.random() < 0.25 and parts:
            parts = parts[:-1]                        # partially filled field
        return ". ".join(parts)

    return {
        "facility_id": f"IND-{fid:05d}",
        "name": f"{rng.choice(FIRST)} {rng.choice(KIND)}",
        "pin_code": zone + f"{rng.randint(1, 99):03d}",
        "district": city,
        "state": state,
        "lat": round(lat + rng.uniform(-0.35, 0.35), 4),
        "lon": round(lon + rng.uniform(-0.35, 0.35), 4),
        "beds": rng.choice(["", str(rng.randint(6, 300))]),
        "services_text": messy(services, missing_field_p * 0.5),
        "procedures_text": messy(procedures, missing_field_p),
        "staff_text": messy(staff, missing_field_p),
        "equipment_text": messy(equipment, missing_field_p),
    }


def generate(n: int = 10_000, seed: int = 42) -> list[dict]:
    rng = random.Random(seed)
    zones = list(ZONES.items())
    weights = []
    for _, meta in zones:
        arch = meta[4]
        weights.append({"metro": 9, "town": 5, "claimy": 4, "sparse": 1.2,
                        "desert": 2.5, "boastful": 2.5}[arch])
    out = []
    for i in range(n):
        zone, meta = rng.choices(zones, weights=weights, k=1)[0]
        out.append(_facility(rng, i + 1, zone, meta))
    return out
