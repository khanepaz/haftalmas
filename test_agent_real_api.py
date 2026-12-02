
# -*- coding: utf-8 -*-

import sys
import io

sys.stdout = io.TextIOWrapper(
    sys.stdout.buffer,
    encoding="utf-8"
)

from modules.ai_core.agent_engine import run
from modules.ai_core.tool_registry import ToolRegistry
from modules.ai_core.tool_executor import ToolExecutor
from modules.ai_core.tool_permissions import ToolPermissionManager
from modules.ai_core.lab_tools import register_lab_tools


def run_test(test_name, records_provider):

    registry = ToolRegistry()
    permissions = ToolPermissionManager()

    permissions.set_policy(
        "get_mechanical_summary",
        enabled=True,
        allowed_channels=["desktop"]
    )

    register_lab_tools(
        registry,
        records_provider
    )

    executor = ToolExecutor(
        registry,
        permissions
    )

    result = run(
        user_message=(
            "با استفاده از ابزار get_mechanical_summary "
            "وضعیت داده‌های آزمایشگاه را بررسی کن و "
            "آمار خواص مکانیکی را گزارش بده. "
            "اگر ابزار خطا برگرداند، همان خطا را توضیح بده. "
            "در صورت نبود داده، هیچ عددی تولید یا حدس نزن."
        ),

        channel="desktop",

        system_prompt=(
            "You are a laboratory data assistant. "
            "You must use the available tool. "
            "Never invent or estimate numerical results. "
            "If the tool reports an error, explain that error "
            "clearly to the user."
        ),

        registry=registry,
        executor=executor,
        permission_manager=permissions
    )

    print("\n" + "=" * 60)
    print("TEST:", test_name)
    print("=" * 60)

    print("AGENT SUCCESS:", result["success"])
    print("ANSWER:", result["answer"])
    print("LLM CALLS:", result["iterations"])
    print("TOOL CYCLES:", result["tool_cycles"])
    print("TOOL CALLS:", result["tool_calls_count"])
    print("ERROR:", result["error"])

    print("=" * 60)


# -----------------------------------------
# TEST 1: No active dataset
# -----------------------------------------

run_test(
    "NO ACTIVE DATASET",
    lambda: None
)


# -----------------------------------------
# TEST 2: Empty filtered dataset
# -----------------------------------------

run_test(
    "EMPTY FILTERED DATASET",
    lambda: []
)
