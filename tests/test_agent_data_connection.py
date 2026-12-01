# tests/test_agent_data_connection.py

import os

from modules.ai_core.data_tools import DataTools
from modules.ai_core.tool_registry import ToolRegistry
from modules.ai_core.tool_executor import ToolExecutor
from modules.ai_core.tool_permissions import ToolPermissionManager
from modules.ai_core.agent_engine import run


# =========================================================
# 1. معرفی فایل CSV به Agent
# =========================================================

sample_path = os.path.join(
    os.path.dirname(__file__),
    "mechanical_sample.csv"
)

data_tools = DataTools({
    "mechanical": sample_path
})


# =========================================================
# 2. ساخت Registry و ثبت ابزارهای DataTools
# =========================================================

registry = ToolRegistry()

data_tools.register(registry)


# =========================================================
# 3. تعریف Permission Manager
# =========================================================

permission_manager = ToolPermissionManager()


# =========================================================
# 4. تعریف مجوز ابزارها برای کانال Desktop
# =========================================================

permission_manager.set_policy(
    "list_datasets",
    enabled=True,
    allowed_channels=["desktop"]
)

permission_manager.set_policy(
    "get_data_overview",
    enabled=True,
    allowed_channels=["desktop"]
)

permission_manager.set_policy(
    "preview_dataset",
    enabled=True,
    allowed_channels=["desktop"]
)


# =========================================================
# 5. ساخت Executor
# =========================================================

executor = ToolExecutor(
    registry,
    permission_manager
)


# =========================================================
# 6. ارسال درخواست به Agent
# =========================================================

user_message = (
    "Dataset mechanical را بررسی کن. "
    "تعداد ردیف‌ها و ستون‌ها را بگو و "
    "5 ردیف اول را نمایش بده."
)

result = run(
    user_message=user_message,
    channel="desktop",
    registry=registry,
    executor=executor,
    permission_manager=permission_manager
)


# =========================================================
# 7. نمایش نتیجه
# =========================================================

print("=" * 60)

print("SUCCESS:")
print(result.get("success"))

print("-" * 60)

print("ANSWER:")
print(result.get("answer"))

print("-" * 60)

print("ERROR:")
print(result.get("error"))

print("-" * 60)

print("TOOL CALLS:")
print(result.get("tool_calls_count"))

print("=" * 60)