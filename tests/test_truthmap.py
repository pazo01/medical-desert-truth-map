"""Unit tests for the triangulation engine and the 4-state rule (stdlib unittest)."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from truthmap import dataset, triangulation
from truthmap.schema import (DATA_DESERT, MEDICAL_DESERT, UNVERIFIED_CLAIM,
                             VERIFIED, CAPABILITIES)


def fac(**kw):
    base = {"facility_id": "IND-00001", "name": "Test Hospital", "pin_code": "302001",
            "services_text": "", "procedures_text": "", "staff_text": "", "equipment_text": ""}
    base.update(kw)
    return base


class TestFacilityStates(unittest.TestCase):
    def test_verified_needs_multiple_concordant_sources(self):
        r = triangulation.score_facility(fac(
            services_text="ICU / critical care unit",
            procedures_text="Ventilator-supported care for critical patients",
            staff_text="1 intensivist on roster",
            equipment_text="2 ventilators, monitors"), "ICU")
        self.assertEqual(r.state, VERIFIED)
        self.assertAlmostEqual(r.corroboration_score, 1.0)
        self.assertFalse(r.no_call)

    def test_claim_without_evidence_is_yellow(self):
        r = triangulation.score_facility(fac(
            services_text="ICU / critical care unit",
            procedures_text="General OPD. Vaccination",
            staff_text="2 MBBS duty doctors",
            equipment_text="X-ray machine"), "ICU")
        self.assertEqual(r.state, UNVERIFIED_CLAIM)
        self.assertEqual(r.corroboration_score, 0.0)

    def test_missing_fields_force_no_call(self):
        r = triangulation.score_facility(fac(
            services_text="ICU / critical care unit"), "ICU")   # nothing checkable
        self.assertEqual(r.state, DATA_DESERT)
        self.assertTrue(r.no_call)

    def test_good_data_without_capability_is_absence(self):
        r = triangulation.score_facility(fac(
            services_text="General OPD. Pharmacy",
            procedures_text="Vaccination. Basic lab tests",
            staff_text="2 MBBS duty doctors. 5 staff nurses",
            equipment_text="X-ray machine. ECG machine"), "ICU")
        self.assertEqual(r.state, MEDICAL_DESERT)

    def test_receipts_quote_source_text(self):
        r = triangulation.score_facility(fac(
            services_text="ICU / critical care unit",
            equipment_text="2 ventilators, multipara monitors"), "ICU")
        ev = r.evidence["equipment_match"]
        self.assertTrue(ev.found)
        self.assertIn("ventilators", ev.source_text)


class TestZoneAggregation(unittest.TestCase):
    def _zone(self, facs, cap="ICU"):
        return triangulation.zone_state(
            [triangulation.score_facility(f, cap) for f in facs])

    def test_sparse_zone_is_data_desert_not_medical_desert(self):
        # facilities exist but their fields are empty -> honest NO-CALL
        facs = [fac(facility_id=f"IND-0000{i}") for i in range(5)]
        z = self._zone(facs)
        self.assertEqual(z["state"], DATA_DESERT)
        self.assertTrue(z["no_call"])

    def test_covered_zone_without_icu_is_medical_desert(self):
        facs = [fac(facility_id=f"IND-0000{i}",
                    services_text="General OPD",
                    procedures_text="Vaccination. Basic lab tests",
                    staff_text="2 MBBS duty doctors",
                    equipment_text="X-ray machine") for i in range(5)]
        z = self._zone(facs)
        self.assertEqual(z["state"], MEDICAL_DESERT)
        self.assertFalse(z["no_call"])

    def test_one_verified_facility_turns_zone_green(self):
        facs = [fac(facility_id=f"IND-0000{i}",
                    services_text="General OPD",
                    procedures_text="Vaccination",
                    staff_text="2 MBBS duty doctors",
                    equipment_text="X-ray machine") for i in range(4)]
        facs.append(fac(facility_id="IND-00099",
                        services_text="ICU / critical care unit",
                        procedures_text="Ventilator-supported care",
                        staff_text="1 intensivist",
                        equipment_text="2 ventilators"))
        z = self._zone(facs)
        self.assertEqual(z["state"], VERIFIED)
        self.assertEqual(z["n_verified"], 1)


class TestWilson(unittest.TestCase):
    def test_bounds(self):
        lo, hi = triangulation.wilson_interval(3, 3)
        self.assertGreater(lo, 0.3)
        self.assertEqual(hi, 1.0)
        lo0, hi0 = triangulation.wilson_interval(0, 0)
        self.assertEqual((lo0, hi0), (0.0, 1.0))

    def test_more_data_narrows_interval(self):
        w3 = triangulation.wilson_interval(2, 3)
        w30 = triangulation.wilson_interval(20, 30)
        self.assertLess(w30[1] - w30[0], w3[1] - w3[0])


class TestDataset(unittest.TestCase):
    def test_generation_is_seeded_and_messy(self):
        a = dataset.generate(200, seed=7)
        b = dataset.generate(200, seed=7)
        self.assertEqual(a, b)
        empty = sum(1 for f in a if not f["staff_text"].strip() or f["staff_text"] in ("N/A", "-"))
        self.assertGreater(empty, 0)   # the mess is the point

    def test_twin_zones_exist(self):
        self.assertIn("345", dataset.ZONES)   # medical desert twin
        self.assertIn("797", dataset.ZONES)   # data desert twin


if __name__ == "__main__":
    unittest.main(verbosity=2)
