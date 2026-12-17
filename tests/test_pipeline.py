"""Automated tests for data generation, cleaning, analytics, insights, and deliverables."""
import json
import sys
import unittest
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src import analysis as A
from src import clean, generate_data
from src.config import CHARTS, CLEAN, DOCS, OVERLAP_HAIRCUT, RAW, REPORTS, TABLES
from src.impact import build_insights


class TestCleaning(unittest.TestCase):
    def test_clean_handles_messy_inputs(self):
        raw = pd.DataFrame([
            {
                "order_id": "ORD-1", "order_date": "2025-01-15", "customer_id": "C1",
                "region": " south ", "channel": "Online", "category": "ELECTRONICS",
                "product": "Electronics Item 1", "unit_price": 100.0, "unit_cost": 60.0,
                "quantity": 2, "discount": 0.10, "returned": "N",
            },
            {
                "order_id": "ORD-1", "order_date": "2025-01-15", "customer_id": "C1",
                "region": "south", "channel": "Online", "category": "Electronics",
                "product": "Electronics Item 1", "unit_price": 100.0, "unit_cost": 60.0,
                "quantity": 2, "discount": 0.10, "returned": "N",
            },
            {
                "order_id": "ORD-2", "order_date": "16-Jan-2025", "customer_id": "C1",
                "region": None, "channel": "Online", "category": "Electronics",
                "product": "Electronics Item 1", "unit_price": 50.0, "unit_cost": 25.0,
                "quantity": 1, "discount": 0.0, "returned": "Y",
            },
            {
                "order_id": "ORD-3", "order_date": "2025-01-17", "customer_id": "C2",
                "region": "North", "channel": "Retail Store", "category": "Apparel",
                "product": "Apparel Item 1", "unit_price": 40.0, "unit_cost": 20.0,
                "quantity": 0, "discount": 0.0, "returned": "N",
            },
        ])
        df, log = clean.clean(raw)
        log_map = dict(zip(log["step"], log["rows"]))

        self.assertEqual(len(df), 2)
        self.assertEqual(log_map["Duplicate orders removed"], 1)
        self.assertEqual(log_map["Rows dropped: missing / non-positive quantity"], 1)
        self.assertEqual(log_map["Missing regions found"], 1)
        self.assertEqual(df.loc[df.order_id == "ORD-2", "region"].iat[0], "South")
        self.assertEqual(df.loc[df.order_id == "ORD-1", "category"].iat[0], "Electronics")
        self.assertAlmostEqual(df.loc[df.order_id == "ORD-1", "revenue"].iat[0], 180.0)
        self.assertAlmostEqual(df.loc[df.order_id == "ORD-1", "profit"].iat[0], 60.0)
        self.assertTrue(bool(df.loc[df.order_id == "ORD-2", "returned"].iat[0]))


class TestAnalyticsAndInsights(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        raw = generate_data.generate(seed=7, n_orders=3000)
        cls.df, _ = clean.clean(raw)

    def test_kpis_and_segments(self):
        kt = A.kpi_table(self.df)
        self.assertIn("Net revenue", kt.index)
        self.assertGreater(kt.loc["Net revenue", "Last 12 months"], 0)
        self.assertGreater(kt.loc["Net profit", "Last 12 months"], 0)

        ltm, _ = A.split_periods(self.df)
        self.assertFalse(A.by_region(ltm).empty)
        self.assertFalse(A.by_category(ltm).empty)
        self.assertFalse(A.by_discount(ltm).empty)
        self.assertFalse(A.by_channel(ltm).empty)

        rfm_df = A.rfm(self.df)
        self.assertIn("segment", rfm_df.columns)
        top_share, n_active = A.concentration(self.df)
        self.assertTrue(0 < top_share <= 1)
        self.assertGreater(n_active, 0)

    def test_insights_and_overlap_haircut(self):
        insights, total, fc, info, ltm_profit = build_insights(self.df)
        self.assertEqual(len(insights), 5)
        self.assertEqual(len(fc), 6)
        self.assertGreater(ltm_profit, 0)
        self.assertGreater(info["backtest_points"], 0)

        for ins in insights[:4]:
            imp = ins["impact"]
            self.assertLessEqual(imp["low"], imp["base"])
            self.assertLessEqual(imp["base"], imp["high"])

        self.assertIsNone(insights[4]["impact"])
        self.assertIn("forecast_range", insights[4])

        expected_base = (
            (1 - OVERLAP_HAIRCUT) * (insights[0]["impact"]["base"] + insights[1]["impact"]["base"])
            + insights[2]["impact"]["base"]
            + insights[3]["impact"]["base"]
        )
        self.assertAlmostEqual(total["base"], expected_base)


class TestDeliverables(unittest.TestCase):
    def test_generated_outputs_exist(self):
        required_files = [
            RAW,
            CLEAN,
            REPORTS / "Executive_Report.pdf",
            DOCS / "index.html",
            ROOT / "presentation" / "script_3min.md",
            TABLES / "kpis.csv",
            TABLES / "insights.json",
            TABLES / "forecast.csv",
            TABLES / "cleaning_log.csv",
            CHARTS / "01_revenue_vs_margin.png",
            CHARTS / "07_impact_ranges.png",
        ]
        for path in required_files:
            self.assertTrue(path.exists(), f"Missing deliverable: {path}")
            self.assertGreater(path.stat().st_size, 0, f"Empty deliverable: {path}")

        data = json.loads((TABLES / "insights.json").read_text(encoding="utf-8"))
        self.assertEqual(len(data["insights"]), 5)
        html = (DOCS / "index.html").read_text(encoding="utf-8")
        self.assertNotIn("__DATA__", html)
        self.assertNotIn("__COMPANY__", html)


if __name__ == "__main__":
    unittest.main()
