
# -*- coding: utf-8 -*-

import os
import sys
import unittest


# =====================================================
# PROJECT PATH
# =====================================================

PROJECT_ROOT = os.path.dirname(
    os.path.dirname(
        os.path.abspath(__file__)
    )
)

if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)


# =====================================================
# IMPORTS
# =====================================================

from modules.ai_core.tool_registry import ToolRegistry
from modules.ai_core.lab_tools import register_lab_tools


# =====================================================
# TEST CLASS
# =====================================================

class TestSteelParetoIntegration(unittest.TestCase):

    def setUp(self):

        # Filtered records

        self.records = [

            {
                "weight_t": 10.0,
                "cause1": "Scratch",
                "cause2": None,
                "downgraded": True,
                "defect": True
            },

            {
                "weight_t": 20.0,
                "cause1": "Scratch",
                "cause2": "Dent",
                "downgraded": True,
                "defect": True
            },

            {
                "weight_t": 30.0,
                "cause1": None,
                "cause2": "Dent",
                "downgraded": False,
                "defect": True
            },

            {
                "weight_t": 40.0,
                "cause1": None,
                "cause2": None,
                "downgraded": True,
                "defect": False
            }
        ]

        # All records include one additional record

        self.all_records = self.records + [

            {
                "weight_t": 50.0,
                "cause1": "Rust",
                "cause2": None,
                "downgraded": False,
                "defect": True
            }
        ]

        # Register tools

        self.registry = ToolRegistry()

        register_lab_tools(
            self.registry,
            records_provider=lambda: self.records,
            all_records_provider=lambda: self.all_records
        )

        self.handler = self.registry.get_tool(
            "analyze_steel_pareto"
        )["handler"]


    # =================================================
    # TEST 1: CAUSE1 / DOWNGRADED / TONS
    # =================================================

    def test_cause1_downgraded_tons(self):

        result = self.handler(
            source="cause1",
            measure="tons",
            cause_scope="downgraded"
        )

        self.assertTrue(result["success"])
        self.assertEqual(result["total"], 70.0)

        self.assertEqual(
            result["causes"][0]["cause"],
            "(not recorded)"
        )

        self.assertEqual(
            result["causes"][0]["value"],
            40.0
        )

        self.assertEqual(
            result["causes"][1]["cause"],
            "Scratch"
        )

        self.assertEqual(
            result["causes"][1]["value"],
            30.0
        )


    # =================================================
    # TEST 2: BOTH / DEFECTS / COILS
    # =================================================

    def test_both_defects_coils(self):

        result = self.handler(
            source="both",
            measure="coils",
            cause_scope="defects"
        )

        self.assertTrue(result["success"])
        self.assertEqual(result["total"], 4.0)
        self.assertEqual(result["cause_count"], 2)

        cause_values = {}

        for item in result["causes"]:
            cause_values[item["cause"]] = item["value"]

        self.assertEqual(
            cause_values["Scratch"],
            2
        )

        self.assertEqual(
            cause_values["Dent"],
            2
        )


    # =================================================
    # TEST 3: CUMULATIVE PERCENTAGE
    # =================================================

    def test_cumulative_percentage(self):

        result = self.handler(
            source="both",
            measure="tons",
            cause_scope="defects"
        )

        self.assertTrue(result["success"])

        cumulative = (
            result["causes"][-1]["cumulative_percentage"]
        )

        self.assertAlmostEqual(
            cumulative,
            100.0
        )


    # =================================================
    # TEST 4: CAUSE2 / DOWNGRADED
    # =================================================

    def test_cause2_downgraded(self):

        result = self.handler(
            source="cause2",
            measure="tons",
            cause_scope="downgraded"
        )

        self.assertTrue(result["success"])

        # Missing cause2 must not create not recorded.

        self.assertEqual(result["total"], 20.0)
        self.assertEqual(result["cause_count"], 1)

        self.assertEqual(
            result["causes"][0]["cause"],
            "Dent"
        )

        self.assertEqual(
            result["causes"][0]["value"],
            20.0
        )


    # =================================================
    # TEST 5: ALL RECORDS SCOPE
    # =================================================

    def test_all_records_scope(self):

        result = self.handler(
            source="cause1",
            measure="tons",
            cause_scope="defects",
            scope="all"
        )

        self.assertTrue(result["success"])

        self.assertEqual(result["scope"], "all")
        self.assertEqual(result["record_count"], 5)
        self.assertEqual(result["total"], 80.0)

        cause_values = {}

        for item in result["causes"]:
            cause_values[item["cause"]] = item["value"]

        self.assertEqual(
            cause_values["Scratch"],
            30.0
        )

        self.assertEqual(
            cause_values["Rust"],
            50.0
        )


    # =================================================
    # TEST 6: INVALID SOURCE
    # =================================================

    def test_invalid_source(self):

        result = self.handler(
            source="invalid",
            measure="tons",
            cause_scope="downgraded"
        )

        self.assertFalse(result["success"])
        self.assertEqual(
            result["error"],
            "Unsupported cause source."
        )


    # =================================================
    # TEST 7: INVALID MEASURE
    # =================================================

    def test_invalid_measure(self):

        result = self.handler(
            source="cause1",
            measure="invalid",
            cause_scope="downgraded"
        )

        self.assertFalse(result["success"])
        self.assertEqual(
            result["error"],
            "Measure must be tons or coils."
        )


    # =================================================
    # TEST 8: INVALID CAUSE SCOPE
    # =================================================

    def test_invalid_cause_scope(self):

        result = self.handler(
            source="cause1",
            measure="tons",
            cause_scope="invalid"
        )

        self.assertFalse(result["success"])
        self.assertEqual(
            result["error"],
            "Invalid cause scope."
        )


    # =================================================
    # TEST 9: INVALID DATA SCOPE
    # =================================================

    def test_invalid_data_scope(self):

        result = self.handler(
            source="cause1",
            measure="tons",
            cause_scope="downgraded",
            scope="invalid"
        )

        self.assertFalse(result["success"])
        self.assertEqual(
            result["error"],
            "Scope must be 'filtered' or 'all'."
        )


    # =================================================
    # TEST 10: EMPTY DATASET
    # =================================================

    def test_empty_dataset(self):

        self.records = []

        result = self.handler(
            source="cause1",
            measure="tons",
            cause_scope="downgraded"
        )

        self.assertFalse(result["success"])
        self.assertEqual(
            result["error"],
            "No records available."
        )

        self.assertEqual(
            result["record_count"],
            0
        )


    # =================================================
    # TEST 11: NO ACTIVE DATASET
    # =================================================

    def test_no_active_dataset(self):

        self.records = None

        result = self.handler(
            source="cause1",
            measure="tons",
            cause_scope="downgraded"
        )

        self.assertFalse(result["success"])
        self.assertEqual(
            result["error"],
            "No active dataset."
        )

# =====================================================
# RUN TESTS
# =====================================================

if __name__ == "__main__":
    unittest.main()
