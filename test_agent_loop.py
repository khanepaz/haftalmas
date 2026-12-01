# -*- coding: utf-8 -*-

import json

from modules.ai_core.agent_loop import AgentLoop
from modules.ai_core.tool_registry import ToolRegistry
from modules.ai_core.tool_executor import ToolExecutor
from modules.ai_core.tool_permissions import ToolPermissionManager
from modules.ai_core.lab_tools import register_lab_tools


# Mock LLM
class FakeLLM:

    def __init__(self):
        self.calls = 0

    def chat(
        self,
        provider_id,
        messages,
        model=None,
        tools=None,
        tool_choice=None
    ):

        self.calls += 1

        # First call: request tool execution
        if self.calls == 1:

            return {
                "success": True,
                "content": None,
                "tool_calls": [
                    {
                        "call_id": "test_call_001",
                        "name": "get_mechanical_summary",
                        "arguments": {}
                    }
                ]
            }

        # Second call: read tool result and answer
        tool_message = messages[-1]
        tool_result = json.loads(
            tool_message["content"]
        )

        summary = tool_result["result"]

        return {
            "success": True,
            "content": (
                "Test completed. "
                "Record count: {}. "
                "YS mean: {}. "
                "UTS mean: {}. "
                "EL mean: {}."
            ).format(
                summary["record_count"],
                summary["properties"]["ys"]["mean"],
                summary["properties"]["uts"]["mean"],
                summary["properties"]["el"]["mean"]
            ),
            "tool_calls": []
        }


# Fake dataset
records = [
    {
        "ys": 300,
        "uts": 400,
        "el": 25
    },
    {
        "ys": 320,
        "uts": 420,
        "el": 30
    }
]


# Setup
registry = ToolRegistry()
permissions = ToolPermissionManager()

permissions.set_policy(
    "get_mechanical_summary",
    enabled=True,
    allowed_channels=["desktop"]
)

register_lab_tools(
    registry,
    lambda: records
)

executor = ToolExecutor(
    registry,
    permissions
)

fake_llm = FakeLLM()


# Run Agent Loop
agent = AgentLoop(
    llm_client=fake_llm,
    registry=registry,
    executor=executor,
    permission_manager=permissions,
    channel="desktop",
    max_iterations=3
)

result = agent.run(
    provider_id="mock",
    messages=[
        {
            "role": "system",
            "content": "Test Agent."
        },
        {
            "role": "user",
            "content": "Summarize mechanical properties."
        }
    ],
    model="mock-model"
)


# Print results
print("=" * 50)
print("SUCCESS:", result["success"])
print("ANSWER:", result["content"])
print("LLM CALLS:", result["iterations"])
print("TOOL CYCLES:", result["tool_cycles"])
print("TOOL CALLS:", result["tool_calls_count"])
print("ERROR:", result["error"])
print("=" * 50)