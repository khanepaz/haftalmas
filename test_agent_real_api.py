
import sys
import io

sys.stdout = io.TextIOWrapper(
    sys.stdout.buffer,
    encoding="utf-8"
)
# -*- coding: utf-8 -*-

from modules.ai_core.agent_engine import run
from modules.ai_core.tool_registry import ToolRegistry
from modules.ai_core.tool_executor import ToolExecutor
from modules.ai_core.tool_permissions import ToolPermissionManager
from modules.ai_core.lab_tools import register_lab_tools


# -----------------------------------------
# 1. Fake dataset
# -----------------------------------------

records = [
    {"ys": 300, "uts": 400, "el": 25},
    {"ys": 320, "uts": 420, "el": 30}
]


# -----------------------------------------
# 2. Register tools
# -----------------------------------------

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


# -----------------------------------------
# 3. Real AgentEngine + Real API
# -----------------------------------------

result = run(
    user_message=(
        "با استفاده از ابزار get_mechanical_summary "
        "آمار خواص مکانیکی را استخراج کن. "
        "میانگین YS، UTS و EL را گزارش بده. "
        "از خودت عددی محاسبه یا حدس نزن."
    ),

    channel="desktop",

    system_prompt=(
        "You are a laboratory data assistant. "
        "Use the available tool to retrieve data. "
        "Never invent numerical results."
    ),

    registry=registry,
    executor=executor,
    permission_manager=permissions
)


# -----------------------------------------
# 4. Display result
# -----------------------------------------

print("=" * 50)

print("SUCCESS:", result["success"])
print("ANSWER:", result["answer"])
print("PROVIDER:", result["provider"])
print("MODEL:", result["model"])
print("LLM CALLS:", result["iterations"])
print("TOOL CYCLES:", result["tool_cycles"])
print("TOOL CALLS:", result["tool_calls_count"])
print("ERROR:", result["error"])

print("=" * 50)
