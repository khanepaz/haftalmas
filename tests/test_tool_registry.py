# -*- coding: utf-8 -*-

import os
import sys
import unittest

PROJECT_ROOT = os.path.dirname(
    os.path.dirname(os.path.abspath(__file__))
)

if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from modules.ai_core.tool_registry import (
    ToolRegistry,
    DuplicateToolError,
    ToolNotFoundError,
    InvalidToolError
)


class ToolRegistryTest(unittest.TestCase):

    def setUp(self):

        self.registry = ToolRegistry()

        self.parameters = {
            "type": "object",
            "properties": {
                "parameter": {
                    "type": "string"
                }
            },
            "required": ["parameter"]
        }

    def test_register_tool(self):

        result = self.registry.register_tool(
            name="analyze_parameter",
            description="Analyze a quality parameter.",
            parameters=self.parameters
        )

        self.assertTrue(result)
        self.assertEqual(self.registry.count(), 1)

        print("REGISTER TOOL TEST PASSED")

    def test_list_tools(self):

        self.registry.register_tool(
            "tool_a",
            "First tool",
            {}
        )

        self.registry.register_tool(
            "tool_b",
            "Second tool",
            {}
        )

        tools = self.registry.list_tools()

        self.assertEqual(len(tools), 2)
        self.assertIn("tool_a", tools)
        self.assertIn("tool_b", tools)

        print("LIST TOOLS TEST PASSED")

    def test_get_tool(self):

        self.registry.register_tool(
            "analyze_parameter",
            "Analyze a parameter.",
            self.parameters
        )

        tool = self.registry.get_tool(
            "analyze_parameter"
        )

        self.assertEqual(
            tool["name"],
            "analyze_parameter"
        )

        self.assertEqual(
            tool["description"],
            "Analyze a parameter."
        )

        self.assertEqual(
            tool["parameters"]["required"],
            ["parameter"]
        )

        print("GET TOOL TEST PASSED")

    def test_duplicate_tool(self):

        self.registry.register_tool(
            "tool_a",
            "First registration",
            {}
        )

        with self.assertRaises(DuplicateToolError):

            self.registry.register_tool(
                "tool_a",
                "Second registration",
                {}
            )

        print("DUPLICATE TOOL TEST PASSED")

    def test_tool_not_found(self):

        with self.assertRaises(ToolNotFoundError):

            self.registry.get_tool(
                "unknown_tool"
            )

        print("TOOL NOT FOUND TEST PASSED")

    def test_invalid_tool(self):

        with self.assertRaises(InvalidToolError):

            self.registry.register_tool(
                "",
                "Invalid tool",
                {}
            )

        with self.assertRaises(InvalidToolError):

            self.registry.register_tool(
                "tool_a",
                "",
                {}
            )

        with self.assertRaises(InvalidToolError):

            self.registry.register_tool(
                "tool_a",
                "Valid description",
                "invalid_parameters"
            )

        print("INVALID TOOL TEST PASSED")

    def test_public_schema(self):

        self.registry.register_tool(
            "analyze_parameter",
            "Analyze a parameter.",
            self.parameters
        )

        schemas = self.registry.get_tools_schema()

        self.assertEqual(len(schemas), 1)

        self.assertEqual(
            schemas[0]["name"],
            "analyze_parameter"
        )

        self.assertNotIn(
            "handler",
            schemas[0]
        )

        print("PUBLIC SCHEMA TEST PASSED")

    def test_unregister_tool(self):

        self.registry.register_tool(
            "tool_a",
            "First tool",
            {}
        )

        result = self.registry.unregister_tool(
            "tool_a"
        )

        self.assertTrue(result)
        self.assertEqual(self.registry.count(), 0)

        print("UNREGISTER TOOL TEST PASSED")

    def test_clear_registry(self):

        self.registry.register_tool(
            "tool_a",
            "First tool",
            {}
        )

        self.registry.register_tool(
            "tool_b",
            "Second tool",
            {}
        )

        self.registry.clear()

        self.assertEqual(self.registry.count(), 0)
        self.assertEqual(self.registry.list_tools(), [])

        print("CLEAR REGISTRY TEST PASSED")


if __name__ == "__main__":
    unittest.main()