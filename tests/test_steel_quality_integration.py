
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

class TestSteelQualityIntegration(unittest.TestCase):

    def setUp(self):

        # Filtered records

        self.records = [

            {
                "weight_t": 10.0,
                "downgraded": True,
                "defect": True,
                "grade": "G1",
                "hr_grade": "H1",
                "hr_mark": "M1",
                "qgrade": "Q1"
            },

            {
                "weight_t": 20.0,
                "downgraded": False,
                "defect": True,
                "grade": "G1",
                "hr_grade": "H1",
                "hr_mark": "M1",
                "qgrade": "Q1"
            },

            {
                "weight_t": 30.0,
                "downgraded": True,
                "defect": False,
                "grade": "G2",
                "hr_grade": "H2",
                "hr_mark": "M2",
                "qgrade": "Q2"
            }
        ]

        # All records

        self.all_records = self.records + [

            {
                "weight_t": 40.0,
                "downgraded": False,
                "defect": True,
                "grade": "G3",
                "hr_grade": "H3",
                "hr_mark": "M3",
                "qgrade": "Q3"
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
            "analyze_steel_quality"
        )["handler"]


    # =================================================
    # TEST 1: OVERALL QUALITY
    # =================================================

    def test_overall_quality(self):

        result = self.handler()

        self.assertTrue(result["success"])

        self.assertEqual(
            result["record_count"],
            3
        )

        self.assertEqual(
            result["totals"]["coils"],
            3
        )

        self.assertAlmostEqual(
            result["totals"]["tons"],
            60.0
        )

        # Downgrade by coils

        self.assertEqual(
            result["quality"]["downgraded"]["coils"]["count"],
            2
        )

        self.assertAlmostEqual(
            result["quality"]["downgraded"]["coils"]["percentage"],
            66.6666667
        )

        # Downgrade by tons

        self.assertAlmostEqual(
            result["quality"]["downgraded"]["tons"]["amount"],
            40.0
        )

        self.assertAlmostEqual(
            result["quality"]["downgraded"]["tons"]["percentage"],
            66.6666667
        )

        # Defects by coils

        self.assertEqual(
            result["quality"]["defects"]["coils"]["count"],
            2
        )

        self.assertAlmostEqual(
            result["quality"]["defects"]["coils"]["percentage"],
            66.6666667
        )

        # Defects by tons

        self.assertAlmostEqual(
            result["quality"]["defects"]["tons"]["amount"],
            30.0
        )

        self.assertAlmostEqual(
            result["quality"]["defects"]["tons"]["percentage"],
            50.0
        )


    # =================================================
    # TEST 2: GROUP ANALYSIS BY GRADE
    # =================================================

    def test_group_analysis_by_grade(self):

        result = self.handler(
            group_field="grade"
        )

        self.assertTrue(result["success"])

        self.assertEqual(
            result["group_count"],
            2
        )

        groups = {}

        for item in result["groups"]:
            groups[item["group"]] = item

        # G1

        g1 = groups["G1"]

        self.assertEqual(
            g1["record_count"],
            2
        )

        self.assertAlmostEqual(
            g1["total_tons"],
            30.0
        )

        self.assertAlmostEqual(
            g1["downgrade_percentage_coils"],
            50.0
        )

        self.assertAlmostEqual(
            g1["downgrade_percentage_tons"],
            33.3333333
        )

        self.assertAlmostEqual(
            g1["defect_percentage_coils"],
            100.0
        )

        self.assertAlmostEqual(
            g1["defect_percentage_tons"],
            100.0
        )

        # G2

        g2 = groups["G2"]

        self.assertEqual(
            g2["record_count"],
            1
        )

        self.assertAlmostEqual(
            g2["total_tons"],
            30.0
        )

        self.assertAlmostEqual(
            g2["downgrade_percentage_coils"],
            100.0
        )

        self.assertAlmostEqual(
            g2["downgrade_percentage_tons"],
            100.0
        )

        self.assertAlmostEqual(
            g2["defect_percentage_coils"],
            0.0
        )

        self.assertAlmostEqual(
            g2["defect_percentage_tons"],
            0.0
        )


    # =================================================
    # TEST 3: ALL RECORDS SCOPE
    # =================================================

    def test_all_records_scope(self):

        result = self.handler(
            scope="all"
        )

        self.assertTrue(result["success"])

        self.assertEqual(
            result["scope"],
            "all"
        )

        self.assertEqual(
            result["record_count"],
            4
        )

        self.assertAlmostEqual(
            result["totals"]["tons"],
            100.0
        )


    # =================================================
    # TEST 4: GROUP ANALYSIS BY HR GRADE
    # =================================================

    def test_group_analysis_by_hr_grade(self):

        result = self.handler(
            group_field="hr_grade"
        )

        self.assertTrue(result["success"])

        self.assertEqual(
            result["group_count"],
            2
        )


    # =================================================
    # TEST 5: INVALID GROUP FIELD
    # =================================================

    def test_invalid_group_field(self):

        result = self.handler(
            group_field="invalid_field"
        )

        self.assertFalse(result["success"])


    # =================================================
    # TEST 6: INVALID SCOPE
    # =================================================

    def test_invalid_scope(self):

        result = self.handler(
            scope="invalid"
        )

        self.assertFalse(result["success"])


    # =================================================
    # TEST 7: EMPTY DATASET
    # =================================================

    def test_empty_dataset(self):

        self.records = []

        result = self.handler()

        self.assertFalse(result["success"])

        self.assertEqual(
            result["record_count"],
            0
        )


    # =================================================
    # TEST 8: NO ACTIVE DATASET
    # =================================================

    def test_no_active_dataset(self):

        self.records = None

        result = self.handler()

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
