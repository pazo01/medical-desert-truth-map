"""Local demo server (stdlib only) for the Medical Desert Truth Map UI.

Mirrors the shape of the Databricks App backend:
  GET  /api/zones                     zone-level 4-state map data
  GET  /api/zone/<zone>/<capability>  trust records + receipts for one zone
  GET  /api/scenarios                 saved planning scenarios (Lakebase stand-in)
  POST /api/scenarios                 save a scenario

Run:  python app/server.py  [port]     (from the project root)
"""
from __future__ import annotations

import json
import sqlite3
import sys
import time
from collections import defaultdict
from http.server import HTTPServer, SimpleHTTPRequestHandler
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "out"
APP = Path(__file__).resolve().parent
DB_PATH = OUT / "scenarios.db"

STATE_ORDER = {"VERIFIED": 0, "UNVERIFIED_CLAIM": 1, "DATA_DESERT": 2, "MEDICAL_DESERT": 3}


def load_data():
    zones = json.loads((OUT / "zones.json").read_text(encoding="utf-8"))
    records = json.loads((OUT / "trust_records.json").read_text(encoding="utf-8"))
    by_zone_cap = defaultdict(list)
    for r in records:
        by_zone_cap[(r["zone"], r["claimed_capability"])].append(r)
    for lst in by_zone_cap.values():
        lst.sort(key=lambda r: (STATE_ORDER.get(r["state"], 9), -r["corroboration_score"]))
    return zones, by_zone_cap


def init_db():
    con = sqlite3.connect(DB_PATH)
    con.execute("""CREATE TABLE IF NOT EXISTS scenarios (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        created REAL, capability TEXT, zone TEXT, note TEXT)""")
    con.commit()
    con.close()


class Handler(SimpleHTTPRequestHandler):
    zones: dict = {}
    by_zone_cap: dict = {}

    def _json(self, obj, status=200):
        body = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        parts = [p for p in self.path.split("?")[0].split("/") if p]
        if not parts:
            self.path = "/index.html"
            return super().do_GET()
        if parts[0] != "api":
            return super().do_GET()
        if parts[1] == "zones":
            return self._json(self.zones)
        if parts[1] == "zone" and len(parts) == 4:
            zone, cap = parts[2], parts[3]
            recs = self.by_zone_cap.get((zone, cap), [])
            return self._json({"zone": zone, "capability": cap, "count": len(recs),
                               "facilities": recs[:400]})
        if parts[1] == "scenarios":
            con = sqlite3.connect(DB_PATH)
            rows = con.execute(
                "SELECT id, created, capability, zone, note FROM scenarios ORDER BY id DESC").fetchall()
            con.close()
            return self._json([{"id": r[0], "created": r[1], "capability": r[2],
                                "zone": r[3], "note": r[4]} for r in rows])
        self._json({"error": "not found"}, 404)

    def do_POST(self):
        if self.path.rstrip("/") == "/api/scenarios":
            n = int(self.headers.get("Content-Length", 0))
            data = json.loads(self.rfile.read(n) or b"{}")
            con = sqlite3.connect(DB_PATH)
            cur = con.execute(
                "INSERT INTO scenarios (created, capability, zone, note) VALUES (?,?,?,?)",
                (time.time(), data.get("capability", ""), data.get("zone", ""),
                 data.get("note", "")))
            con.commit()
            sid = cur.lastrowid
            con.close()
            return self._json({"ok": True, "id": sid})
        self._json({"error": "not found"}, 404)

    def log_message(self, fmt, *args):  # keep the console quiet
        pass


def main():
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8765
    print(f"Loading trust records...", flush=True)
    Handler.zones, Handler.by_zone_cap = load_data()
    init_db()
    import os
    os.chdir(APP)   # serve index.html from app/
    print(f"Medical Desert Truth Map -> http://localhost:{port}", flush=True)
    HTTPServer(("127.0.0.1", port), Handler).serve_forever()


if __name__ == "__main__":
    main()
