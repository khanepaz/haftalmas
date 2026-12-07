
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

class TestSteelParetoExecutor(unittest.TestCase):

    def setUp(self):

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
            "analyze_steel_pareto",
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
            "analyze_steel_pareto",
            {
                "source": "both",
                "measure": "tons",
                "cause_scope": "defects"
            },
            channel="desktop"
        )

        self.assertTrue(result["success"])

        self.assertEqual(
            result["tool"],
            "analyze_steel_pareto"
        )

        self.assertIsNotNone(result["result"])

        self.assertTrue(
            result["result"]["success"]
        )

        self.assertEqual(
            result["result"]["scope"],
            "filtered"
        )


    # =================================================
    # TEST 2: INVALID ENUM ARGUMENT
    # =================================================

    def test_invalid_source(self):

        result = self.executor.execute(
            "analyze_steel_pareto",
            {
                "source": "invalid",
                "measure": "tons",
                "cause_scope": "defects"
            },
            channel="desktop"
        )

        self.assertFalse(result["success"])

        self.assertIsNone(result["result"])

        self.assertIn(
            "Invalid value for 'source'",
            result["error"]
        )


    # =================================================
    # TEST 3: PERMISSION DENIED
    # =================================================

    def test_permission_denied(self):

        self.permissions.set_policy(
            "analyze_steel_pareto",
            enabled=False,
            allowed_channels=["desktop"]
        )

        result = self.executor.execute(
            "analyze_steel_pareto",
            {
                "source": "cause1",
                "measure": "tons",
                "cause_scope": "defects"
            },
            channel="desktop"
        )

        self.assertFalse(result["success"])

        self.assertIsNone(result["result"])

        self.assertIn(
            "not permitted",
            result["error"]
        )


    # =================================================
    # TEST 4: EMPTY DATASET
    # =================================================

    def test_empty_dataset(self):

        self.records = []

        result = self.executor.execute(
            "analyze_steel_pareto",
            {
                "source": "cause1",
                "measure": "tons",
                "cause_scope": "downgraded"
            },
            channel="desktop"
        )

        self.assertFalse(result["success"])

        self.assertIsNotNone(result["result"])

        self.assertFalse(
            result["result"]["success"]
        )

        self.assertEqual(
            result["error"],
            "No records available."
        )


# =====================================================
# RUN TESTS
# =====================================================

if __name__ == "__main__":
    unittest.main()
