# -*- coding: utf-8 -*-

import os
import sys
import copy
import unittest

# Add project root to sys.path
PROJECT_ROOT = os.path.dirname(
    os.path.dirname(os.path.abspath(__file__))
)

if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from modules.ai_core.agent_loop import AgentLoop


# ============================================================
# Fake Registry
# ============================================================

class FakeRegistry(object):

    def get_tools_schema(self):
        return [
            {
                "type": "function",
                "function": {
                    "name": "calculator",
                    "description": "Perform a calculation",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "expression": {
                                "type": "string"
                            }
                        },
                        "required": ["expression"]
                    }
                }
            }
        ]


# ============================================================
# Fake Permission Manager
# ============================================================

class FakePermissionManager(object):

    def __init__(self):
        self.allowed_tools = ["calculator"]

    def is_allowed(self, tool_name, channel):
        return tool_name in self.allowed_tools

    def check_permission(self, tool_name, channel):
        if not self.is_allowed(tool_name, channel):
            raise Exception(
                "Permission denied: {}".format(tool_name)
            )

        return True


# ============================================================
# Fake Executor
# ============================================================

class FakeExecutor(object):

    def __init__(self):
        self.calls = []

    def execute(self, tool_name, arguments, *args, **kwargs):

        self.calls.append({
            "name": tool_name,
            "arguments": copy.deepcopy(arguments)
        })

        return {
            "success": True,
            "result": "executed",
            "error": None
        }


# ============================================================
# Fake LLM Client
# ============================================================

class FakeLLMClient(object):

    def __init__(self, response):
        self.response = response
        self.calls = []

    def chat(
        self,
        provider_id,
        messages,
        model=None,
        tools=None,
        tool_choice=None
    ):

        self.calls.append({
            "provider_id": provider_id,
            "messages": copy.deepcopy(messages),
            "model": model,
            "tools": copy.deepcopy(tools),
            "tool_choice": tool_choice
        })

        return copy.deepcopy(
            self.response
        )


# ============================================================
# Agent Loop Validation Tests
# ============================================================

class AgentLoopValidationTestCase(unittest.TestCase):

    def create_agent(self, tool_calls):

        response = {
            "success": True,
            "content": None,
            "tool_calls": tool_calls,
            "error": None
        }

        self.llm = FakeLLMClient(response)

        self.registry = FakeRegistry()

        self.executor = FakeExecutor()

        self.permission_manager = (
            FakePermissionManager()
        )

        self.agent = AgentLoop(
            llm_client=self.llm,
            registry=self.registry,
            executor=self.executor,
            permission_manager=self.permission_manager,
            channel="desktop",
            max_iterations=2
        )

        return self.agent

    def run_agent(self, agent):

        return agent.run(
            provider_id="test_provider",
            messages=[
                {
                    "role": "user",
                    "content": "Run a tool"
                }
            ]
        )

    def assert_invalid_tool_call(
        self,
        result,
        expected_error
    ):

        self.assertFalse(
            result["success"]
        )

        self.assertIsNotNone(
            result["error"]
        )

        self.assertIn(
            expected_error.lower(),
            result["error"].lower()
        )

        self.assertEqual(
            len(self.executor.calls),
            0
        )

    # --------------------------------------------------------
    # Test 1: Missing call_id
    # --------------------------------------------------------

    def test_missing_call_id_rejected(self):

        tool_calls = [
            {
                "name": "calculator",
                "arguments": {
                    "expression": "2 + 2"
                }
            }
        ]

        agent = self.create_agent(
            tool_calls
        )

        result = self.run_agent(agent)

        self.assert_invalid_tool_call(
            result,
            "call_id"
        )

    # --------------------------------------------------------
    # Test 2: Empty tool name
    # --------------------------------------------------------

    def test_empty_tool_name_rejected(self):

        tool_calls = [
            {
                "call_id": "call_1",
                "name": "",
                "arguments": {}
            }
        ]

        agent = self.create_agent(
            tool_calls
        )

        result = self.run_agent(agent)

        self.assert_invalid_tool_call(
            result,
            "name"
        )

    # --------------------------------------------------------
    # Test 3: Arguments must be a dictionary
    # --------------------------------------------------------

    def test_non_dict_arguments_rejected(self):

        tool_calls = [
            {
                "call_id": "call_1",
                "name": "calculator",
                "arguments": "expression=2+2"
            }
        ]

        agent = self.create_agent(
            tool_calls
        )

        result = self.run_agent(agent)

        self.assert_invalid_tool_call(
            result,
            "arguments"
        )

    # --------------------------------------------------------
    # Test 4: Unknown tool
    # --------------------------------------------------------

    def test_unregistered_tool_rejected(self):

        tool_calls = [
            {
                "call_id": "call_1",
                "name": "delete_all_files",
                "arguments": {}
            }
        ]

        agent = self.create_agent(
            tool_calls
        )

        result = self.run_agent(agent)

        self.assert_invalid_tool_call(
            result,
            "unknown"
        )

    # --------------------------------------------------------
    # Test 5: Tool calls must be a list
    # --------------------------------------------------------

    def test_invalid_tool_calls_container_rejected(self):

        tool_calls = {
            "call_1": {
                "name": "calculator",
                "arguments": {
                    "expression": "2 + 2"
                }
            }
        }

        agent = self.create_agent(
            tool_calls
        )

        result = self.run_agent(agent)

        self.assert_invalid_tool_call(
            result,
            "tool_calls"
        )


# ============================================================
# Run Tests
# ============================================================

if __name__ == "__main__":
    unittest.main()