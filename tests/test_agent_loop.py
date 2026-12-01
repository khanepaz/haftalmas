# -*- coding: utf-8 -*-

import os
import sys
import json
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

    def __init__(self, allowed_tools=None):
        if allowed_tools is None:
            allowed_tools = ["calculator"]

        self.allowed_tools = allowed_tools
        self.check_calls = []

    def is_allowed(self, tool_name, channel):
        self.check_calls.append(
            (tool_name, channel)
        )

        return tool_name in self.allowed_tools

    def check_permission(self, tool_name, channel):
        if not self.is_allowed(tool_name, channel):
            raise Exception(
                "Permission denied: " + tool_name
            )

        return True


# ============================================================
# Fake Executor
# ============================================================

class FakeExecutor(object):

    def __init__(self):
        self.calls = []

    def execute(self, tool_name, arguments, *args, **kwargs):
        self.calls.append(
            {
                "name": tool_name,
                "arguments": copy.deepcopy(arguments)
            }
        )

        if tool_name != "calculator":
            return {
                "success": False,
                "result": None,
                "error": "Unknown tool"
            }

        expression = arguments.get("expression")

        if expression == "2 + 2":
            value = 4

        elif expression == "5 * 5":
            value = 25

        else:
            return {
                "success": False,
                "result": None,
                "error": "Unsupported expression"
            }

        return {
            "success": True,
            "result": value,
            "error": None
        }


# ============================================================
# Fake LLM Client
# ============================================================

class FakeLLMClient(object):

    def __init__(self, responses):
        self.responses = responses
        self.calls = []
        self.call_index = 0

    def chat(
        self,
        provider_id,
        messages,
        model=None,
        tools=None,
        tool_choice=None
    ):
        self.calls.append(
            {
                "provider_id": provider_id,
                "messages": copy.deepcopy(messages),
                "model": model,
                "tools": copy.deepcopy(tools),
                "tool_choice": tool_choice
            }
        )

        if self.call_index >= len(self.responses):
            return {
                "success": False,
                "content": None,
                "tool_calls": [],
                "error": "No fake response available"
            }

        response = copy.deepcopy(
            self.responses[self.call_index]
        )

        self.call_index += 1

        return response


# ============================================================
# Agent Loop Tests
# ============================================================

class AgentLoopTestCase(unittest.TestCase):

    def create_agent(
        self,
        responses,
        allowed_tools=None,
        max_iterations=5
    ):
        self.llm = FakeLLMClient(responses)

        self.registry = FakeRegistry()

        self.executor = FakeExecutor()

        self.permission_manager = FakePermissionManager(
            allowed_tools
        )

        self.agent = AgentLoop(
            llm_client=self.llm,
            registry=self.registry,
            executor=self.executor,
            permission_manager=self.permission_manager,
            channel="desktop",
            max_iterations=max_iterations
        )

        return self.agent

    # --------------------------------------------------------
    # Test 1: Normal response without tool calls
    # --------------------------------------------------------

    def test_normal_response(self):

        responses = [
            {
                "success": True,
                "content": "Hello!",
                "tool_calls": [],
                "error": None
            }
        ]

        agent = self.create_agent(responses)

        result = agent.run(
            provider_id="test_provider",
            messages=[
                {
                    "role": "user",
                    "content": "Hello"
                }
            ]
        )

        self.assertTrue(result["success"])

        self.assertEqual(
            result["content"],
            "Hello!"
        )

        self.assertEqual(
            len(self.llm.calls),
            1
        )

        self.assertEqual(
            result["iterations"],
            1
        )

        self.assertEqual(
            result["tool_cycles"],
            0
        )

        self.assertEqual(
            len(self.executor.calls),
            0
        )

    # --------------------------------------------------------
    # Test 2: Tool call followed by final response
    # --------------------------------------------------------

    def test_tool_then_final_response(self):

        responses = [
            {
                "success": True,
                "content": None,
                "tool_calls": [
                    {
                        "call_id": "call_1",
                        "name": "calculator",
                        "arguments": {
                            "expression": "2 + 2"
                        }
                    }
                ],
                "error": None
            },
            {
                "success": True,
                "content": "The result is 4.",
                "tool_calls": [],
                "error": None
            }
        ]

        agent = self.create_agent(responses)

        result = agent.run(
            provider_id="test_provider",
            messages=[
                {
                    "role": "user",
                    "content": "Calculate 2 + 2"
                }
            ]
        )

        self.assertTrue(result["success"])

        self.assertEqual(
            result["content"],
            "The result is 4."
        )

        self.assertEqual(
            len(self.llm.calls),
            2
        )

        self.assertEqual(
            result["iterations"],
            2
        )

        self.assertEqual(
            result["tool_cycles"],
            1
        )

        self.assertEqual(
            len(self.executor.calls),
            1
        )

        second_call_messages = self.llm.calls[1]["messages"]

        self.assertEqual(
            second_call_messages[-1]["role"],
            "tool"
        )

        actual_result = json.loads(
            second_call_messages[-1]["content"]
        )

        self.assertEqual(
            actual_result,
            {
                "success": True,
                "result": 4,
                "error": None
            }
        )

    # --------------------------------------------------------
    # Test 3: Tools are sent to LLM
    # --------------------------------------------------------

    def test_tools_are_sent_to_llm(self):

        responses = [
            {
                "success": True,
                "content": "Done",
                "tool_calls": [],
                "error": None
            }
        ]

        agent = self.create_agent(responses)

        result = agent.run(
            provider_id="test_provider",
            messages=[
                {
                    "role": "user",
                    "content": "Do something"
                }
            ]
        )

        self.assertTrue(result["success"])

        first_call = self.llm.calls[0]

        self.assertIsNotNone(
            first_call["tools"]
        )

        self.assertEqual(
            first_call["tool_choice"],
            "auto"
        )

        self.assertEqual(
            first_call["tools"][0]["function"]["name"],
            "calculator"
        )

    # --------------------------------------------------------
    # Test 4: Disallowed tool is not sent to LLM
    # --------------------------------------------------------

    def test_disallowed_tool_not_sent(self):

        responses = [
            {
                "success": True,
                "content": "No tools available",
                "tool_calls": [],
                "error": None
            }
        ]

        agent = self.create_agent(
            responses,
            allowed_tools=[]
        )

        result = agent.run(
            provider_id="test_provider",
            messages=[
                {
                    "role": "user",
                    "content": "Calculate something"
                }
            ]
        )

        self.assertTrue(result["success"])

        self.assertIsNone(
            self.llm.calls[0]["tools"]
        )

        self.assertEqual(
            len(self.executor.calls),
            0
        )

    # --------------------------------------------------------
    # Test 5: Permission is checked before execution
    # --------------------------------------------------------

    def test_permission_checked_before_execution(self):

        responses = [
            {
                "success": True,
                "content": None,
                "tool_calls": [
                    {
                        "call_id": "call_1",
                        "name": "calculator",
                        "arguments": {
                            "expression": "2 + 2"
                        }
                    }
                ],
                "error": None
            },
            {
                "success": True,
                "content": "Finished",
                "tool_calls": [],
                "error": None
            }
        ]

        agent = self.create_agent(
            responses,
            allowed_tools=["calculator"]
        )

        result = agent.run(
            provider_id="test_provider",
            messages=[
                {
                    "role": "user",
                    "content": "Calculate 2 + 2"
                }
            ]
        )

        self.assertTrue(result["success"])

        self.assertGreaterEqual(
            len(self.permission_manager.check_calls),
            1
        )

        self.assertEqual(
            len(self.executor.calls),
            1
        )

    # --------------------------------------------------------
    # Test 6: LLM error
    # --------------------------------------------------------

    def test_llm_error(self):

        responses = [
            {
                "success": False,
                "content": None,
                "tool_calls": [],
                "error": "Connection error"
            }
        ]

        agent = self.create_agent(responses)

        result = agent.run(
            provider_id="test_provider",
            messages=[
                {
                    "role": "user",
                    "content": "Hello"
                }
            ]
        )

        self.assertFalse(
            result["success"]
        )

        self.assertEqual(
            len(self.executor.calls),
            0
        )

    # --------------------------------------------------------
    # Test 7: Maximum tool cycles
    # --------------------------------------------------------

    def test_max_iterations(self):

        responses = [
            # Tool cycle 1
            {
                "success": True,
                "content": None,
                "tool_calls": [
                    {
                        "call_id": "call_1",
                        "name": "calculator",
                        "arguments": {
                            "expression": "2 + 2"
                        }
                    }
                ],
                "error": None
            },

            # Tool cycle 2
            {
                "success": True,
                "content": None,
                "tool_calls": [
                    {
                        "call_id": "call_2",
                        "name": "calculator",
                        "arguments": {
                            "expression": "5 * 5"
                        }
                    }
                ],
                "error": None
            },

            # Final LLM call:
            # Another tool call is requested,
            # but it must NOT be executed.
            {
                "success": True,
                "content": None,
                "tool_calls": [
                    {
                        "call_id": "call_3",
                        "name": "calculator",
                        "arguments": {
                            "expression": "2 + 2"
                        }
                    }
                ],
                "error": None
            }
        ]

        agent = self.create_agent(
            responses,
            max_iterations=2
        )

        result = agent.run(
            provider_id="test_provider",
            messages=[
                {
                    "role": "user",
                    "content": "Calculate"
                }
            ]
        )

        # Agent should stop safely.
        self.assertFalse(
            result["success"]
        )

        # Two tool cycles + one final LLM call.
        self.assertEqual(
            len(self.llm.calls),
            3
        )

        # LLM call counter.
        self.assertEqual(
            result["iterations"],
            3
        )

        # Maximum allowed tool cycles.
        self.assertEqual(
            result["tool_cycles"],
            2
        )

        # Only the first two tools may execute.
        self.assertEqual(
            len(self.executor.calls),
            2
        )

        # Verify the first tool execution.
        self.assertEqual(
            self.executor.calls[0]["arguments"]["expression"],
            "2 + 2"
        )

        # Verify the second tool execution.
        self.assertEqual(
            self.executor.calls[1]["arguments"]["expression"],
            "5 * 5"
        )

        # The third tool request must not execute.
        expressions = [
            call["arguments"]["expression"]
            for call in self.executor.calls
        ]

        self.assertNotIn(
            "2 + 2",
            expressions[1:]
        )

        # Verify that the final LLM call received
        # results from the previous two tool cycles.
        final_call_messages = self.llm.calls[2]["messages"]

        tool_messages = [
            message
            for message in final_call_messages
            if message.get("role") == "tool"
        ]

        self.assertEqual(
            len(tool_messages),
            2
        )

        # Final result indicates the cycle limit.
        self.assertIn(
            "Maximum Agent tool cycles reached",
            result["error"]
        )

    # --------------------------------------------------------
    # Test 8: Original messages are not modified
    # --------------------------------------------------------

    def test_original_messages_not_modified(self):

        responses = [
            {
                "success": True,
                "content": "Hello!",
                "tool_calls": [],
                "error": None
            }
        ]

        agent = self.create_agent(responses)

        original_messages = [
            {
                "role": "user",
                "content": "Hello"
            }
        ]

        backup_messages = copy.deepcopy(
            original_messages
        )

        result = agent.run(
            provider_id="test_provider",
            messages=original_messages
        )

        self.assertTrue(
            result["success"]
        )

        self.assertEqual(
            original_messages,
            backup_messages
        )

    # --------------------------------------------------------
    # Test 9: Multiple tool calls in one response
    # --------------------------------------------------------

    def test_multiple_tool_calls_in_one_response(self):

        responses = [
            {
                "success": True,
                "content": None,
                "tool_calls": [
                    {
                        "call_id": "call_1",
                        "name": "calculator",
                        "arguments": {
                            "expression": "2 + 2"
                        }
                    },
                    {
                        "call_id": "call_2",
                        "name": "calculator",
                        "arguments": {
                            "expression": "5 * 5"
                        }
                    }
                ],
                "error": None
            },
            {
                "success": True,
                "content": "The results are 4 and 25.",
                "tool_calls": [],
                "error": None
            }
        ]

        agent = self.create_agent(responses)

        result = agent.run(
            provider_id="test_provider",
            messages=[
                {
                    "role": "user",
                    "content": "Calculate 2 + 2 and 5 * 5"
                }
            ]
        )

        # Final Agent response
        self.assertTrue(
            result["success"]
        )

        self.assertEqual(
            result["content"],
            "The results are 4 and 25."
        )

        # LLM should be called twice
        self.assertEqual(
            len(self.llm.calls),
            2
        )

        # Both tools should be executed
        self.assertEqual(
            len(self.executor.calls),
            2
        )

        # Verify execution order
        self.assertEqual(
            self.executor.calls[0]["arguments"]["expression"],
            "2 + 2"
        )

        self.assertEqual(
            self.executor.calls[1]["arguments"]["expression"],
            "5 * 5"
        )

        # Retrieve tool messages from second LLM call
        second_call_messages = self.llm.calls[1]["messages"]

        tool_messages = [
            message
            for message in second_call_messages
            if message.get("role") == "tool"
        ]

        # Exactly two tool messages
        self.assertEqual(
            len(tool_messages),
            2
        )

        # Verify correct Call ID mapping
        self.assertEqual(
            tool_messages[0]["tool_call_id"],
            "call_1"
        )

        self.assertEqual(
            tool_messages[1]["tool_call_id"],
            "call_2"
        )

        # Verify actual results
        first_result = json.loads(
            tool_messages[0]["content"]
        )

        second_result = json.loads(
            tool_messages[1]["content"]
        )

        self.assertEqual(
            first_result["result"],
            4
        )

        self.assertEqual(
            second_result["result"],
            25
        )

    # --------------------------------------------------------
    # Test 10: Executor exception handling
    # --------------------------------------------------------

    def test_executor_exception_handling(self):

        responses = [
            {
                "success": True,
                "content": None,
                "tool_calls": [
                    {
                        "call_id": "call_error",
                        "name": "calculator",
                        "arguments": {
                            "expression": "2 + 2"
                        }
                    }
                ],
                "error": None
            },
            {
                "success": True,
                "content": "The tool encountered an error.",
                "tool_calls": [],
                "error": None
            }
        ]

        agent = self.create_agent(responses)

        # Replace executor execution with a function
        # that intentionally raises an exception.
        def raising_execute(
            tool_name,
            arguments,
            *args,
            **kwargs
        ):
            raise RuntimeError(
                "Simulated tool execution failure"
            )

        self.executor.execute = raising_execute

        result = agent.run(
            provider_id="test_provider",
            messages=[
                {
                    "role": "user",
                    "content": "Calculate 2 + 2"
                }
            ]
        )

        # Agent should not crash
        self.assertTrue(
            result["success"]
        )

        self.assertEqual(
            result["content"],
            "The tool encountered an error."
        )

        # LLM should be called again after tool failure
        self.assertEqual(
            len(self.llm.calls),
            2
        )

        # Tool error should be returned to the LLM
        second_call_messages = self.llm.calls[1]["messages"]

        tool_messages = [
            message
            for message in second_call_messages
            if message.get("role") == "tool"
        ]

        self.assertEqual(
            len(tool_messages),
            1
        )

        self.assertEqual(
            tool_messages[0]["tool_call_id"],
            "call_error"
        )

        tool_result = json.loads(
            tool_messages[0]["content"]
        )

        self.assertFalse(
            tool_result["success"]
        )

        self.assertIn(
            "Simulated tool execution failure",
            tool_result["error"]
        )

    # --------------------------------------------------------
    # Test 11: Unauthorized tool call is blocked
    # --------------------------------------------------------

    def test_unauthorized_tool_call_is_blocked(self):

        responses = [
            {
                "success": True,
                "content": None,
                "tool_calls": [
                    {
                        "call_id": "call_denied",
                        "name": "calculator",
                        "arguments": {
                            "expression": "2 + 2"
                        }
                    }
                ],
                "error": None
            },
            {
                "success": True,
                "content": "The tool was not permitted.",
                "tool_calls": [],
                "error": None
            }
        ]

        # Calculator is NOT allowed
        agent = self.create_agent(
            responses,
            allowed_tools=[]
        )

        result = agent.run(
            provider_id="test_provider",
            messages=[
                {
                    "role": "user",
                    "content": "Calculate 2 + 2"
                }
            ]
        )

        # Agent should continue and return final response
        self.assertTrue(
            result["success"]
        )

        self.assertEqual(
            result["content"],
            "The tool was not permitted."
        )

        # LLM should be called again after denial
        self.assertEqual(
            len(self.llm.calls),
            2
        )

        # Unauthorized tool must NEVER execute
        self.assertEqual(
            len(self.executor.calls),
            0
        )

        # A tool message should report the denial
        second_call_messages = self.llm.calls[1]["messages"]

        tool_messages = [
            message
            for message in second_call_messages
            if message.get("role") == "tool"
        ]

        self.assertEqual(
            len(tool_messages),
            1
        )

        self.assertEqual(
            tool_messages[0]["tool_call_id"],
            "call_denied"
        )

        denial_result = json.loads(
            tool_messages[0]["content"]
        )

        self.assertFalse(
            denial_result["success"]
        )

        self.assertIn(
            "permission",
            denial_result["error"].lower()
        )


# ============================================================
# Run Tests
# ============================================================

if __name__ == "__main__":
    unittest.main()