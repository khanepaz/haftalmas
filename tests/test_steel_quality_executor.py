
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

from modules.ai_core.tool_executor import ToolExecutor
from modules.ai_core.tool_permissions import ToolPermissionManager


# =====================================================
# TEST CLASS
# =====================================================

class TestSteelQualityExecutor(unittest.TestCase):

    def setUp(self):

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

        self.registry = ToolRegistry()

        register_lab_tools(
            self.registry,
            records_provider=lambda: self.records,
            all_records_provider=lambda: self.records
        )

        self.permissions = ToolPermissionManager()

        self.permissions.set_policy(
            "analyze_steel_quality",
            enabled=True,
            allowed_channels=["desktop"]
        )

        self.executor = ToolExecutor(
            self.registry,
            self.permissions
        )


    # =================================================
    # TEST 1: SUCCESSFUL EXECUTION
    # =================================================

    def test_successful_execution(self):

        result = self.executor.execute(
            "analyze_steel_quality",
            {},
            channel="desktop"
        )

        self.assertTrue(result["success"])

        self.assertEqual(
            result["tool"],
            "analyze_steel_quality"
        )

        self.assertIsNotNone(result["result"])

        self.assertTrue(
            result["result"]["success"]
        )

        self.assertEqual(
            result["result"]["record_count"],
            3
        )

        self.assertAlmostEqual(
            result["result"]["totals"]["tons"],
            60.0
        )


    # =================================================
    # TEST 2: GROUP ANALYSIS
    # =================================================

    def test_group_analysis(self):

        result = self.executor.execute(
            "analyze_steel_quality",
            {
                "group_field": "grade"
            },
            channel="desktop"
        )

        self.assertTrue(result["success"])

        self.assertTrue(
            result["result"]["success"]
        )

        self.assertEqual(
            result["result"]["group_count"],
            2
        )


    # =================================================
    # TEST 3: INVALID GROUP FIELD
    # =================================================

    def test_invalid_group_field(self):

        result = self.executor.execute(
            "analyze_steel_quality",
            {
                "group_field": "invalid_field"
            },
            channel="desktop"
        )

        self.assertFalse(result["success"])

        self.assertIsNone(result["result"])

        self.assertIn(
            "Invalid value for 'group_field'",
            result["error"]
        )


    # =================================================
    # TEST 4: PERMISSION DENIED
    # =================================================

    def test_permission_denied(self):

        self.permissions.set_policy(
            "analyze_steel_quality",
            enabled=False,
            allowed_channels=["desktop"]
        )

        result = self.executor.execute(
            "analyze_steel_quality",
            {},
            channel="desktop"
        )

        self.assertFalse(result["success"])

        self.assertIsNone(result["result"])

        self.assertIn(
            "not permitted",
            result["error"]
        )


    # =================================================
    # TEST 5: EMPTY DATASET
    # =================================================

    def test_empty_dataset(self):

        self.records = []

        result = self.executor.execute(
            "analyze_steel_quality",
            {},
            channel="desktop"
        )

        self.assertFalse(result["success"])

        self.assertIsNotNone(result["result"])

        self.assertFalse(
            result["result"]["success"]
        )

        self.assertEqual(
            result["error"],
            "No records available for the selected scope."
        )


# =====================================================
# RUN TESTS
# =====================================================

if __name__ == "__main__":
    unittest.main()
