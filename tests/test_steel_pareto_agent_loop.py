
# -*- coding: utf-8 -*-

import os
import sys
import json
import unittest


PROJECT_ROOT = os.path.dirname(
    os.path.dirname(os.path.abspath(__file__))
)

if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)


from modules.ai_core.agent_loop import AgentLoop
from modules.ai_core.tool_registry import ToolRegistry
from modules.ai_core.lab_tools import register_lab_tools
from modules.ai_core.tool_executor import ToolExecutor
from modules.ai_core.tool_permissions import ToolPermissionManager


class FakeLLMClient(object):

    def __init__(self):
        self.calls = 0
        self.received_tool_results = []

    def chat(
        self,
        provider_id,
        messages,
        model=None,
        tools=None,
        tool_choice=None
    ):

        self.calls += 1

        # First call: request Pareto tool.

        if self.calls == 1:

            return {
                "success": True,
                "content": None,
                "tool_calls": [
                    {
                        "call_id": "call_pareto_001",
                        "name": "analyze_steel_pareto",
                        "arguments": {
                            "source": "both",
                            "measure": "tons",
                            "cause_scope": "defects"
                        }
                    }
                ]
            }

        # Second call: receive tool result
        # and return final answer.

        for message in messages:

            if message.get("role") == "tool":

                self.received_tool_results.append(
                    json.loads(message.get("content"))
                )

        return {
            "success": True,
            "content": "Steel Pareto analysis completed.",
            "tool_calls": []
        }


class SteelParetoAgentLoopTest(unittest.TestCase):

    def setUp(self):

        self.records = [
            {
                "weight_t": 10,
                "cause1": "Scratch",
                "cause2": None,
                "downgraded": True,
                "defect": True
            },
            {
                "weight_t": 20,
                "cause1": "Scratch",
                "cause2": "Dent",
                "downgraded": True,
                "defect": True
            }
        ]

        self.registry = ToolRegistry()

        register_lab_tools(
            self.registry,
            lambda: self.records,
            lambda: self.records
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

        self.fake_llm = FakeLLMClient()

        self.agent = AgentLoop(
            llm_client=self.fake_llm,
            registry=self.registry,
            executor=self.executor,
            permission_manager=self.permissions,
            channel="desktop",
            max_iterations=5
        )

    def test_pareto_agent_end_to_end(self):

        response = self.agent.run(
            provider_id="test_provider",
            messages=[
                {
                    "role": "user",
                    "content": "Analyze steel defects Pareto."
                }
            ],
            model="test_model"
        )

        self.assertTrue(response["success"])

        self.assertEqual(
            response["content"],
            "Steel Pareto analysis completed."
        )

        self.assertEqual(
            response["tool_cycles"],
            1
        )

        self.assertEqual(
            response["tool_calls_count"],
            1
        )

        self.assertEqual(
            response["iterations"],
            2
        )

        self.assertEqual(
            self.fake_llm.calls,
            2
        )

        self.assertEqual(
            len(self.fake_llm.received_tool_results),
            1
        )

        tool_result = self.fake_llm.received_tool_results[0]

        self.assertTrue(tool_result["success"])

        self.assertEqual(
            tool_result["tool"],
            "analyze_steel_pareto"
        )

        pareto_result = tool_result["result"]

        self.assertTrue(pareto_result["success"])

        self.assertEqual(
            pareto_result["total"],
            50
        )

        self.assertEqual(
            pareto_result["cause_count"],
            2
        )

        self.assertEqual(
            len(response["messages"]),
            4
        )


if __name__ == "__main__":
    unittest.main()
