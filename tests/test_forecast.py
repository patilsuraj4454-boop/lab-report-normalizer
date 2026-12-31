import unittest

from lab_normalizer import build_report, forecast_series, linear_regression


class ForecastTests(unittest.TestCase):
    def test_linear_regression_exact_line(self):
        fit = linear_regression([0, 30, 60], [100, 110, 120])
        self.assertAlmostEqual(fit["slope"], 1 / 3, places=4)
        self.assertEqual(fit["r_squared"], 1.0)

    def test_forecast_next_point(self):
        points = [
            {"date": "2026-01-01", "value": 100},
            {"date": "2026-01-31", "value": 110},
            {"date": "2026-03-02", "value": 120},
        ]
        result = forecast_series(points, horizon_days=30)
        self.assertAlmostEqual(result["forecast"]["value"], 130, places=1)
        self.assertAlmostEqual(result["slope_per_30_days"], 10, places=1)

    def test_outlier_z_score(self):
        points = [
            {"date": f"2026-0{i}-01", "value": v}
            for i, v in enumerate([100, 101, 99, 100, 101, 200], start=1)
        ]
        result = forecast_series(points)
        self.assertTrue(result["outliers"])
        self.assertGreaterEqual(abs(result["outliers"][0]["z_score"]), 2.0)

    def test_report_includes_forecast(self):
        report = build_report(
            "Glucose: 180 mg/dL 2026-01-10\n"
            "Glucose: 160 mg/dL 2026-02-10\n"
            "Glucose: 140 mg/dL 2026-03-10\n"
        )
        self.assertIn("glucose", report["forecast"])
        self.assertLess(
            report["forecast"]["glucose"]["forecast"]["value"], 140
        )


if __name__ == "__main__":
    unittest.main()
