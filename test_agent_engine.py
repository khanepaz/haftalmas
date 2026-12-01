
# -*- coding: utf-8 -*-

import json

from modules.ai_core import agent_engine
from modules.ai_core.agent_engine import run
from modules.ai_core.tool_registry import ToolRegistry
from modules.ai_core.tool_executor import ToolExecutor
from modules.ai_core.tool_permissions import ToolPermissionManager
from modules.ai_core.lab_tools import register_lab_tools


# 1. Fake LLM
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

        if self.calls == 1:

            return {
                "success": True,
                "content": None,
                "tool_calls": [
                    {
                        "call_id": "engine_test_001",
                        "name": "get_mechanical_summary",
                        "arguments": {}
                    }
                ]
            }

        tool_message = messages[-1]

        tool_result = json.loads(
            tool_message["content"]
        )

        summary = tool_result["result"]

        answer = (
            "Engine test completed. "
            "Records: {}. "
            "YS: {}. "
            "UTS: {}. "
            "EL: {}."
        ).format(
            summary["record_count"],
            summary["properties"]["ys"]["mean"],
            summary["properties"]["uts"]["mean"],
            summary["properties"]["el"]["mean"]
        )

        return {
            "success": True,
            "content": answer,
            "tool_calls": []
        }


# 2. Fake dataset
records = [
    {"ys": 300, "uts": 400, "el": 25},
    {"ys": 320, "uts": 420, "el": 30}
]


# 3. Temporary configuration
agent_engine._load_config = lambda: {
    "enabled": True,
    "desktop": {
        "provider_id": "mock",
        "model": "mock-model"
    },
    "agent": {
        "max_cycles": 3
    }
}


# 4. Register tool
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


# 5. Replace real LLM temporarily
fake_llm = FakeLLM()

agent_engine.llm_client = fake_llm


# 6. Run through AgentEngine
result = run(
    user_message="Summarize mechanical properties.",
    channel="desktop",
    registry=registry,
    executor=executor,
    permission_manager=permissions
)


# 7. Print result
print("=" * 50)
print("SUCCESS:", result["success"])
print("ANSWER:", result["answer"])
print("LLM CALLS:", result["iterations"])
print("TOOL CYCLES:", result["tool_cycles"])
print("TOOL CALLS:", result["tool_calls_count"])
print("ERROR:", result["error"])
print("ENGINE VERSION:", result["engine_version"])
print("=" * 50)
