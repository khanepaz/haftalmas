# -*- coding: utf-8 -*-

import os
import sys
import unittest

PROJECT_ROOT = os.path.dirname(
    os.path.dirname(os.path.abspath(__file__))
)

if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from modules.ai_core.tool_registry import ToolRegistry
from modules.ai_core.tool_executor import ToolExecutor


class ToolExecutorTest(unittest.TestCase):

    def setUp(self):

        self.registry = ToolRegistry()
        self.executor = ToolExecutor(self.registry)

    def sample_handler(self, value):

        return value * 2

    def test_successful_execution(self):

        self.registry.register_tool(
            name="double_value",
            description="Doubles a numeric value.",
            parameters={},
            handler=self.sample_handler
        )

        result = self.executor.execute(
            "double_value",
            {"value": 5}
        )

        self.assertTrue(result["success"])
        self.assertEqual(result["result"], 10)
        self.assertEqual(result["tool"], "double_value")
        self.assertIsNone(result["error"])

        print("SUCCESSFUL EXECUTION TEST PASSED")

    def test_tool_not_found(self):

        result = self.executor.execute(
            "unknown_tool",
            {}
        )

        self.assertFalse(result["success"])
        self.assertIsNone(result["result"])
        self.assertIsNotNone(result["error"])

        print("TOOL NOT FOUND TEST PASSED")

    def test_missing_handler(self):

        self.registry.register_tool(
            name="description_only",
            description="Tool without handler.",
            parameters={}
        )

        result = self.executor.execute(
            "description_only",
            {}
        )

        self.assertFalse(result["success"])
        self.assertIn(
            "handler",
            result["error"].lower()
        )

        print("MISSING HANDLER TEST PASSED")

    def test_invalid_arguments_type(self):

        self.registry.register_tool(
            name="double_value",
            description="Doubles a numeric value.",
            parameters={},
            handler=self.sample_handler
        )

        result = self.executor.execute(
            "double_value",
            "invalid"
        )

        self.assertFalse(result["success"])
        self.assertIsNotNone(result["error"])

        print("INVALID ARGUMENTS TEST PASSED")

    def test_handler_error(self):

        def failing_handler():

            raise ValueError("Test failure")

        self.registry.register_tool(
            name="failing_tool",
            description="Tool that fails.",
            parameters={},
            handler=failing_handler
        )

        result = self.executor.execute(
            "failing_tool",
            {}
        )

        self.assertFalse(result["success"])
        self.assertIn(
            "execution failed",
            result["error"].lower()
        )

        print("HANDLER ERROR TEST PASSED")

    def test_none_arguments(self):

        def no_argument_handler():

            return "OK"

        self.registry.register_tool(
            name="simple_tool",
            description="Tool without arguments.",
            parameters={},
            handler=no_argument_handler
        )

        result = self.executor.execute(
            "simple_tool"
        )

        self.assertTrue(result["success"])
        self.assertEqual(result["result"], "OK")

        print("NONE ARGUMENTS TEST PASSED")


if __name__ == "__main__":
    unittest.main()