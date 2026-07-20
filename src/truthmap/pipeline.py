"""End-to-end pipeline: generate/load facilities -> triangulate -> zone map data.

Outputs (out/):
  facilities.json     the raw messy dataset (synthetic stand-in for the 10k)
  trust_records.json  one trust record per facility x capability (with receipts)
  zones.json          zone-level 4-state aggregation the map consumes

Run:  python -m truthmap.pipeline  [--n 10000]  (from src/)
"""
from __future__ import annotations

import argparse
import json
import time
from collections import defaultdict
from pathlib import Path

from . import dataset, receipts, triangulation
from .schema import CAPABILITIES

OUT_DIR = Path(__file__).resolve().parents[2] / "out"


def run(n: int = 10_000, seed: int = 42) -> dict:
    t0 = time.time()
    facilities = dataset.generate(n, seed)

    trust_records = []
    by_zone_cap = defaultdict(list)
    for fac in facilities:
        for cap in CAPABILITIES:
            rec = triangulation.score_facility(fac, cap)
            rec.trace_ref = f"local://traces/{rec.facility_id}/{cap}"
            trust_records.append(rec)
            by_zone_cap[(rec.zone, cap)].append(rec)

    zones_out = {}
    for zone, meta in dataset.ZONES.items():
        city, state, lat, lon, _arch = meta
        caps = {}
        for cap in CAPABILITIES:
            caps[cap] = triangulation.zone_state(by_zone_cap.get((zone, cap), []))
        zones_out[zone] = {"city": city, "state": state, "lat": lat, "lon": lon,
                           "capabilities": caps}

    OUT_DIR.mkdir(exist_ok=True)
    (OUT_DIR / "facilities.json").write_text(
        json.dumps(facilities, ensure_ascii=False), encoding="utf-8")

    # trust records with their receipt inline (the UI's "receipts panel")
    serial = []
    for rec in trust_records:
        d = rec.to_dict()
        d["trace"] = receipts.build_trace(rec)
        serial.append(d)
    (OUT_DIR / "trust_records.json").write_text(
        json.dumps(serial, ensure_ascii=False), encoding="utf-8")
    (OUT_DIR / "zones.json").write_text(
        json.dumps(zones_out, ensure_ascii=False, indent=1), encoding="utf-8")

    stats = defaultdict(int)
    for rec in trust_records:
        stats[rec.state] += 1
    return {"facilities": len(facilities), "trust_records": len(trust_records),
            "states": dict(stats), "seconds": round(time.time() - t0, 1)}


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=10_000)
    ap.add_argument("--seed", type=int, default=42)
    args = ap.parse_args()
    print(json.dumps(run(args.n, args.seed), indent=2))
