
# -*- coding: utf-8 -*-

import os
import sys
import unittest


# Find project root automatically.
TEST_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(TEST_DIR)

if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)


from modules import color_analytics


class SteelTimeSeriesTests(unittest.TestCase):

    def test_day_period_uses_gregorian_sort_key(self):

        key, label = color_analytics.period_of(
            "2026-12-05",
            "day"
        )

        self.assertEqual(key, "2026-12-05")
        self.assertTrue(label)

    def test_week_starts_on_saturday(self):

        saturday_key, saturday_label = (
            color_analytics.period_of(
                "2026-12-05",
                "week"
            )
        )

        sunday_key, sunday_label = (
            color_analytics.period_of(
                "2026-12-06",
                "week"
            )
        )

        friday_key, friday_label = (
            color_analytics.period_of(
                "2026-12-04",
                "week"
            )
        )

        self.assertEqual(saturday_key, "2026-12-05")
        self.assertEqual(sunday_key, "2026-12-05")
        self.assertEqual(friday_key, "2026-11-28")

    def test_period_groups_ignores_missing_dates(self):

        records = [
            {"date": "2026-12-05", "ys": 300},
            {"date": "2026-12-06", "ys": 400},
            {"date": None, "ys": 500}
        ]

        groups = color_analytics.period_groups(
            records,
            "day"
        )

        self.assertEqual(len(groups), 2)
        self.assertEqual(
            [item[0] for item in groups],
            ["2026-12-05", "2026-12-06"]
        )

    def test_period_series_keeps_simple_mean_by_default(self):

        records = [
            {
                "date": "2026-12-05",
                "ys": 300,
                "weight_t": 5.0
            },
            {
                "date": "2026-12-05",
                "ys": 400,
                "weight_t": 15.0
            }
        ]

        labels, series = color_analytics.period_series(
            records,
            "day",
            None,
            "ys",
            "tons"
        )

        self.assertEqual(len(labels), 1)
        self.assertEqual(len(series), 1)
        self.assertEqual(series[0][0], "All")

        self.assertAlmostEqual(
            series[0][1][0],
            350.0
        )

    def test_grouped_series_selects_top_group_by_tonnage(self):

        records = [
            {
                "date": "2026-12-05",
                "hr_mark": "A",
                "ys": 300,
                "weight_t": 5.0
            },
            {
                "date": "2026-12-05",
                "hr_mark": "B",
                "ys": 400,
                "weight_t": 20.0
            },
            {
                "date": "2026-12-05",
                "hr_mark": "C",
                "ys": 350,
                "weight_t": 10.0
            }
        ]

        labels, series = color_analytics.period_series(
            records,
            "day",
            "hr_mark",
            "ys",
            "tons",
            top_n=1
        )

        self.assertEqual(len(labels), 1)
        self.assertEqual(len(series), 1)
        self.assertEqual(series[0][0], "B")

        self.assertAlmostEqual(
            series[0][1][0],
            400.0
        )

    def test_weighted_mean_uses_tonnage(self):

        records = [
            {
                "date": "2026-12-05",
                "ys": 300,
                "weight_t": 5.0
            },
            {
                "date": "2026-12-05",
                "ys": 400,
                "weight_t": 15.0
            }
        ]

        labels, series = color_analytics.period_series(
            records,
            "day",
            None,
            "ys",
            "tons",
            weight_field="weight_t"
        )

        self.assertAlmostEqual(
            series[0][1][0],
            375.0
        )

    def test_weighted_mean_ignores_invalid_weights(self):

        records = [
            {"date": "2026-12-05", "ys": 300, "weight_t": 5.0},
            {"date": "2026-12-05", "ys": 400, "weight_t": 15.0},
            {"date": "2026-12-05", "ys": 500, "weight_t": 0},
            {"date": "2026-12-05", "ys": 600, "weight_t": -10},
            {"date": "2026-12-05", "ys": 700, "weight_t": None},
            {"date": "2026-12-05", "ys": 800, "weight_t": float("nan")},
            {"date": "2026-12-05", "ys": 900, "weight_t": float("inf")},
            {"date": "2026-12-05", "ys": 1000, "weight_t": True}
        ]

        labels, series = color_analytics.period_series(
            records,
            "day",
            None,
            "ys",
            "tons",
            weight_field="weight_t"
        )

        self.assertAlmostEqual(
            series[0][1][0],
            375.0
        )

    def test_weighted_mean_ignores_invalid_metrics(self):

        records = [
            {"date": "2026-12-05", "ys": 300, "weight_t": 5.0},
            {"date": "2026-12-05", "ys": 400, "weight_t": 15.0},
            {"date": "2026-12-05", "ys": None, "weight_t": 20.0},
            {"date": "2026-12-05", "ys": float("nan"), "weight_t": 20.0},
            {"date": "2026-12-05", "ys": float("inf"), "weight_t": 20.0},
            {"date": "2026-12-05", "ys": True, "weight_t": 20.0},
            {"date": "2026-12-05", "ys": "invalid", "weight_t": 20.0}
        ]

        labels, series = color_analytics.period_series(
            records,
            "day",
            None,
            "ys",
            "tons",
            weight_field="weight_t"
        )

        self.assertAlmostEqual(
            series[0][1][0],
            375.0
        )

    def test_weighted_mean_returns_none_without_valid_pairs(self):

        records = [
            {"date": "2026-12-05", "ys": 300, "weight_t": 0},
            {"date": "2026-12-05", "ys": 400, "weight_t": -5},
            {"date": "2026-12-05", "ys": None, "weight_t": 10}
        ]

        labels, series = color_analytics.period_series(
            records,
            "day",
            None,
            "ys",
            "tons",
            weight_field="weight_t"
        )

        self.assertIsNone(
            series[0][1][0]
        )

    def test_weighted_mean_is_calculated_independently_per_group(self):

        records = [
            {"date": "2026-12-05", "hr_mark": "A", "ys": 300, "weight_t": 5.0},
            {"date": "2026-12-05", "hr_mark": "A", "ys": 400, "weight_t": 15.0},
            {"date": "2026-12-05", "hr_mark": "B", "ys": 500, "weight_t": 10.0}
        ]

        labels, series = color_analytics.period_series(
            records,
            "day",
            "hr_mark",
            "ys",
            "tons",
            top_n=2,
            weight_field="weight_t"
        )

        result = dict(
            (name, values[0])
            for name, values in series
        )

        self.assertAlmostEqual(result["A"], 375.0)
        self.assertAlmostEqual(result["B"], 500.0)


if __name__ == "__main__":
    unittest.main()
