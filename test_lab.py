import unittest
from lab import parse_report, timeline, normalize, DISCLAIMER

class TestLab(unittest.TestCase):
    def test_glucose_conversion(self):
        v, unit = normalize("glucose", 10, "mmol/L")
        self.assertEqual(unit, "mg/dL")
        self.assertAlmostEqual(v, 180.16, places=1)
    def test_parse_and_timeline(self):
        recs = parse_report("Glucose: 180 mg/dL 2026-01-10\nGlucose: 8.9 mmol/L 2026-02-10")
        tl = timeline(recs)
        self.assertEqual(len(tl["glucose"]["points"]), 2)
        self.assertEqual(tl["glucose"]["trend"]["direction"], "down")
    def test_low_confidence_flags(self):
        recs = parse_report("Glucose: 150 2026-03-10")
        self.assertEqual(recs[0]["confidence"], "low")
        self.assertIn("missing_unit_low_confidence", recs[0]["flags"])
    def test_creatinine_umol(self):
        v, _ = normalize("creatinine", 106, "umol/L")
        self.assertAlmostEqual(v, 1.2, places=1)
    def test_disclaimer(self):
        self.assertIn("Non-diagnostic", DISCLAIMER)

if __name__ == "__main__":
    unittest.main()
