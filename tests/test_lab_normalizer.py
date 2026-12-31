import unittest

from lab_normalizer import (
    DISCLAIMER,
    build_report,
    chart_data,
    latest_values,
    normalize,
    parse_date,
    parse_report,
    records_to_csv,
    resolve_analyte,
    review_queue,
    timeline,
)


class TestNormalize(unittest.TestCase):
    def test_glucose_mmol_to_mgdl(self):
        value, unit = normalize("glucose", 10, "mmol/L")
        self.assertEqual(unit, "mg/dL")
        self.assertAlmostEqual(value, 180.16, places=1)

    def test_creatinine_umol(self):
        value, _ = normalize("creatinine", 106, "umol/L")
        self.assertAlmostEqual(value, 1.2, places=1)

    def test_hba1c_ifcc_to_ngsp(self):
        value, unit = normalize("hba1c", 53, "mmol/mol")
        self.assertEqual(unit, "%")
        self.assertAlmostEqual(value, 7.0, places=1)

    def test_missing_or_unknown_unit(self):
        self.assertEqual(normalize("glucose", 100, None)[0], None)
        self.assertEqual(normalize("glucose", 100, "stones")[0], None)

    def test_aliases(self):
        self.assertEqual(resolve_analyte("Fasting Glucose"), "glucose")
        self.assertEqual(resolve_analyte("Hb"), "hemoglobin")
        self.assertIsNone(resolve_analyte("mystery test"))


class TestParser(unittest.TestCase):
    def test_header_date_applies_to_following_lines(self):
        records = parse_report("Date: 2026-01-10\nGlucose: 180 mg/dL")
        self.assertEqual(records[0]["date"], "2026-01-10")
        self.assertEqual(records[0]["confidence"], "high")

    def test_indian_date_format(self):
        self.assertEqual(parse_date("10/01/2026"), "2026-01-10")
        records = parse_report("Glucose: 180 mg/dL 10/01/2026")
        self.assertEqual(records[0]["date"], "2026-01-10")

    def test_hba1c_label_with_digit(self):
        records = parse_report("HbA1c: 53 mmol/mol 2026-02-10")
        self.assertEqual(records[0]["analyte"], "hba1c")
        self.assertAlmostEqual(records[0]["normalized_value"], 7.0, places=1)

    def test_low_confidence_flags(self):
        records = parse_report("Glucose: 150 2026-03-10")
        self.assertEqual(records[0]["confidence"], "low")
        self.assertIn("missing_unit_low_confidence", records[0]["flags"])
        self.assertEqual(len(review_queue(records)), 1)

    def test_unknown_analyte_kept_not_dropped(self):
        records = parse_report("Mystery: 5 mg/dL 2026-01-10")
        self.assertEqual(len(records), 1)
        self.assertIn("unknown_analyte", records[0]["flags"])


class TestTimelineAndReport(unittest.TestCase):
    TEXT = (
        "Glucose: 180 mg/dL 2026-01-10\n"
        "Glucose: 8.9 mmol/L 2026-02-10\n"
        "Hemoglobin: 135 g/L 2026-01-10"
    )

    def test_timeline_trend(self):
        series = timeline(parse_report(self.TEXT))
        self.assertEqual(len(series["glucose"]["points"]), 2)
        self.assertEqual(series["glucose"]["trend"]["direction"], "down")
        self.assertEqual(series["hemoglobin"]["points"][0]["value"], 13.5)

    def test_latest_and_chart(self):
        records = parse_report(self.TEXT)
        self.assertEqual(latest_values(records)["glucose"]["date"], "2026-02-10")
        chart = chart_data(records, "glucose")
        self.assertEqual(chart["labels"], ["2026-01-10", "2026-02-10"])

    def test_build_report_and_csv(self):
        report = build_report(self.TEXT)
        self.assertIn("Non-diagnostic", report["disclaimer"])
        self.assertEqual(report["summary"]["total_records"], 3)
        csv_text = records_to_csv(report["records"])
        self.assertIn("normalized_value", csv_text.splitlines()[0])
        self.assertIn("glucose", csv_text)

    def test_disclaimer(self):
        self.assertIn("Non-diagnostic", DISCLAIMER)


if __name__ == "__main__":
    unittest.main()
