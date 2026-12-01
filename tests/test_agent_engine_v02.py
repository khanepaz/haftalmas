# -*- coding: utf-8 -*-

import os
import sys
import unittest

from unittest.mock import patch


PROJECT_ROOT = os.path.dirname(
    os.path.dirname(os.path.abspath(__file__))
)

if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)


from modules.ai_core import agent_engine
from modules.ai_core.tool_permissions import (
    ToolPermissionManager
)


# =========================================================
# Fake Registry
# =========================================================

class FakeRegistry(object):

    def get_tools_schema(self):

        return [
            {
                "type": "function",
                "function": {
                    "name": "get_data_overview",
                    "description": "Get dataset overview",
                    "parameters": {
                        "type": "object",
                        "properties": {},
                        "required": []
                    }
                }
            }
        ]


# =========================================================
# Fake Executor
# =========================================================

class FakeExecutor(object):

    def __init__(self):

        self.calls = []

    def execute(
        self,
        tool_name,
        arguments
    ):

        self.calls.append({
            "tool": tool_name,
            "arguments": arguments
        })

        return {
            "success": True,
            "tool": tool_name,
            "result": {
                "rows": 100,
                "columns": 15
            },
            "error": None
        }


# =========================================================
# Test Agent Engine v0.2
# =========================================================

class TestAgentEngineV02(unittest.TestCase):

    def setUp(self):

        self.config = {
            "enabled": True,

            "desktop": {
                "provider_id": "test_provider",
                "model": "test_model"
            },

            "bale": {
                "enabled": True,
                "provider_id": "test_provider",
                "model": "test_model"
            },

            "agent": {
                "max_cycles": 3
            }
        }

        self.config_patch = patch(
            "modules.ai_core.agent_engine."
            "config_manager.load_config",
            return_value=self.config
        )

        self.config_patch.start()

        self.addCleanup(
            self.config_patch.stop
        )


    # -----------------------------------------------------
    # Legacy Mode
    # -----------------------------------------------------

    def test_legacy_mode(self):

        def fake_chat(
            provider_id,
            messages,
            model=None
        ):

            return {
                "success": True,
                "content": "Legacy response",
                "provider": provider_id,
                "model": model,
                "error": None
            }

        with patch(
            "modules.ai_core.agent_engine."
            "llm_client.chat",
            side_effect=fake_chat
        ):

            result = agent_engine.run(
                "Hello"
            )

        self.assertTrue(
            result["success"]
        )

        self.assertEqual(
            result["answer"],
            "Legacy response"
        )

        self.assertEqual(
            result["engine_version"],
            "0.2"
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
            result["tool_calls_count"],
            0
        )


    # -----------------------------------------------------
    # Tool Calling Integration
    # -----------------------------------------------------

    def test_tool_calling_integration(self):

        registry = FakeRegistry()
        executor = FakeExecutor()

        permissions = ToolPermissionManager()

        permissions.set_policy(
            "get_data_overview",
            enabled=True,
            allowed_channels=["desktop"]
        )

        responses = [
            {
                "success": True,
                "content": None,
                "tool_calls": [
                    {
                        "call_id": "call_001",
                        "name": "get_data_overview",
                        "arguments": {}
                    }
                ],
                "provider": "test_provider",
                "model": "test_model",
                "error": None
            },

            {
                "success": True,
                "content": (
                    "Dataset contains 100 rows "
                    "and 15 columns."
                ),
                "tool_calls": [],
                "provider": "test_provider",
                "model": "test_model",
                "error": None
            }
        ]

        call_count = []

        def fake_chat(
            provider_id,
            messages,
            model=None,
            tools=None,
            tool_choice=None
        ):

            call_count.append({
                "provider_id": provider_id,
                "messages": messages,
                "model": model,
                "tools": tools,
                "tool_choice": tool_choice
            })

            return responses.pop(0)

        with patch(
            "modules.ai_core.agent_engine."
            "llm_client.chat",
            side_effect=fake_chat
        ):

            result = agent_engine.run(
                user_message="Give me dataset overview",
                registry=registry,
                executor=executor,
                permission_manager=permissions
            )

        # Final result

        self.assertTrue(
            result["success"]
        )

        self.assertEqual(
            result["answer"],
            "Dataset contains 100 rows "
            "and 15 columns."
        )

        # Agent Loop metrics

        self.assertEqual(
            result["iterations"],
            2
        )

        self.assertEqual(
            result["tool_cycles"],
            1
        )

        self.assertEqual(
            result["tool_calls_count"],
            1
        )

        # Tool execution

        self.assertEqual(
            len(executor.calls),
            1
        )

        self.assertEqual(
            executor.calls[0]["tool"],
            "get_data_overview"
        )

        # LLM requests

        self.assertEqual(
            len(call_count),
            2
        )

        self.assertIsNotNone(
            call_count[0]["tools"]
        )

        self.assertEqual(
            call_count[0]["tool_choice"],
            "auto"
        )


    # -----------------------------------------------------
    # Permission Denied
    # -----------------------------------------------------

    def test_disallowed_tool_not_exposed(self):

        registry = FakeRegistry()
        executor = FakeExecutor()

        permissions = ToolPermissionManager()

        permissions.set_policy(
            "get_data_overview",
            enabled=True,
            allowed_channels=["bale"]
        )

        def fake_chat(
            provider_id,
            messages,
            model=None,
            tools=None,
            tool_choice=None
        ):

            self.assertIsNone(
                tools
            )

            return {
                "success": True,
                "content": "No authorized tools available.",
                "tool_calls": [],
                "provider": provider_id,
                "model": model,
                "error": None
            }

        with patch(
            "modules.ai_core.agent_engine."
            "llm_client.chat",
            side_effect=fake_chat
        ):

            result = agent_engine.run(
                user_message="Show overview",
                channel="desktop",
                registry=registry,
                executor=executor,
                permission_manager=permissions
            )

        self.assertTrue(
            result["success"]
        )

        self.assertEqual(
            executor.calls,
            []
        )

        self.assertEqual(
            result["tool_calls_count"],
            0
        )


    # -----------------------------------------------------
    # Partial Dependency Injection
    # -----------------------------------------------------

    def test_partial_tool_dependencies_rejected(self):

        result = agent_engine.run(
            user_message="Test",
            registry=FakeRegistry()
        )

        self.assertFalse(
            result["success"]
        )

        self.assertIn(
            "must be provided together",
            result["error"]
        )


    # -----------------------------------------------------
    # Agent Cycle Configuration
    # -----------------------------------------------------

    def test_max_cycles_configuration(self):

        config = {
            "agent": {
                "max_cycles": 20
            }
        }

        result = agent_engine._get_max_iterations(
            config
        )

        self.assertEqual(
            result,
            10
        )


if __name__ == "__main__":

    unittest.main()