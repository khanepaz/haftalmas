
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

        # First call: request Steel Quality tool.

        if self.calls == 1:

            return {
                "success": True,
                "content": None,
                "tool_calls": [
                    {
                        "call_id": "call_quality_001",
                        "name": "analyze_steel_quality",
                        "arguments": {
                            "group_field": "grade",
                            "scope": "filtered"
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
            "content": "Steel quality analysis completed.",
            "tool_calls": []
        }


class SteelQualityAgentLoopTest(unittest.TestCase):

    def setUp(self):

        self.records = [
            {
                "weight_t": 10,
                "grade": "G1",
                "downgraded": True,
                "defect": True
            },
            {
                "weight_t": 20,
                "grade": "G1",
                "downgraded": False,
                "defect": True
            },
            {
                "weight_t": 30,
                "grade": "G2",
                "downgraded": True,
                "defect": False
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
            "analyze_steel_quality",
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

    def test_quality_agent_end_to_end(self):

        response = self.agent.run(
            provider_id="test_provider",
            messages=[
                {
                    "role": "user",
                    "content": (
                        "Analyze steel downgrade and defect "
                        "percentages by grade."
                    )
                }
            ],
            model="test_model"
        )

        # Agent response

        self.assertTrue(response["success"])

        self.assertEqual(
            response["content"],
            "Steel quality analysis completed."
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

        # Tool result received by the LLM

        self.assertEqual(
            len(self.fake_llm.received_tool_results),
            1
        )

        tool_result = self.fake_llm.received_tool_results[0]

        self.assertTrue(tool_result["success"])

        self.assertEqual(
            tool_result["tool"],
            "analyze_steel_quality"
        )

        quality_result = tool_result["result"]

        self.assertTrue(quality_result["success"])

        # Overall totals

        self.assertEqual(
            quality_result["totals"]["coils"],
            3
        )

        self.assertEqual(
            quality_result["totals"]["tons"],
            60
        )

        # Downgrade results

        self.assertEqual(
            quality_result["quality"]["downgraded"]["coils"]["count"],
            2
        )

        self.assertAlmostEqual(
            quality_result["quality"]["downgraded"]["coils"]["percentage"],
            66.6666667,
            places=5
        )

        self.assertEqual(
            quality_result["quality"]["downgraded"]["tons"]["amount"],
            40
        )

        # Defect results

        self.assertEqual(
            quality_result["quality"]["defects"]["coils"]["count"],
            2
        )

        self.assertAlmostEqual(
            quality_result["quality"]["defects"]["tons"]["percentage"],
            50.0,
            places=5
        )

        # Grouped results

        self.assertEqual(
            quality_result["group_field"],
            "grade"
        )

        self.assertEqual(
            quality_result["group_count"],
            2
        )

        groups = quality_result["groups"]

        self.assertEqual(
            len(groups),
            2
        )

        group_g1 = next(
            group for group in groups
            if group["group"] == "G1"
        )

        self.assertEqual(
            group_g1["record_count"],
            2
        )

        self.assertEqual(
            group_g1["total_tons"],
            30
        )

        self.assertAlmostEqual(
            group_g1["downgrade_percentage_coils"],
            50.0,
            places=5
        )

        self.assertAlmostEqual(
            group_g1["downgrade_percentage_tons"],
            33.3333333,
            places=5
        )

        self.assertAlmostEqual(
            group_g1["defect_percentage_coils"],
            100.0,
            places=5
        )

        self.assertAlmostEqual(
            group_g1["defect_percentage_tons"],
            100.0,
            places=5
        )

        self.assertEqual(
            len(response["messages"]),
            4
        )


if __name__ == "__main__":
    unittest.main()
