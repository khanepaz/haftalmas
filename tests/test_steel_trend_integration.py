
# -*- coding: utf-8 -*-

import os
import sys
import unittest

TEST_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(TEST_DIR)

if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from modules.ai_core.tool_registry import ToolRegistry
from modules.ai_core.lab_tools import register_lab_tools


class SteelTrendIntegrationTest(unittest.TestCase):

    def setUp(self):

        self.records = [
            {
                "coil": "100001",
                "date": "2026-01-10",
                "grade": "A",
                "ys": 300,
                "weight_t": 5
            },
            {
                "coil": "100002",
                "date": "2026-01-20",
                "grade": "A",
                "ys": 400,
                "weight_t": 15
            },
            {
                "coil": "100003",
                "date": "2026-01-25",
                "grade": "B",
                "ys": 500,
                "weight_t": 10
            }
        ]

        self.registry = ToolRegistry()

        register_lab_tools(
            self.registry,
            records_provider=lambda: self.records
        )

        tool = self.registry.get_tool(
            "analyze_steel_trend"
        )

        self.handler = tool["handler"]

    def test_weighted_average_through_registered_tool(self):

        result = self.handler(
            metric="ys",
            period="month",
            group_field="none",
            measure="tons"
        )

        self.assertTrue(result["success"])

        self.assertEqual(
            result["aggregation_method"],
            "weighted_by_weight_t"
        )

        self.assertEqual(
            result["labels"],
            ["1404/10", "1404/11"]
        )

        self.assertEqual(
            len(result["series"]),
            1
        )

        self.assertEqual(
            result["series"][0]["name"],
            "All"
        )

        values = result["series"][0]["values"]

        self.assertAlmostEqual(values[0], 375.0)
        self.assertAlmostEqual(values[1], 500.0)

    def test_weighted_average_is_independent_per_group(self):

        result = self.handler(
            metric="ys",
            period="month",
            group_field="grade",
            measure="tons",
            top_n=6
        )

        self.assertTrue(result["success"])

        values = {}

        for item in result["series"]:
            values[item["name"]] = item["values"]

        self.assertAlmostEqual(values["A"][0], 375.0)
        self.assertIsNone(values["A"][1])

        self.assertIsNone(values["B"][0])
        self.assertAlmostEqual(values["B"][1], 500.0)


if __name__ == "__main__":
    unittest.main()
