
# -*- coding: utf-8 -*-

from modules.ai_core.app_context import AppContextProvider
from modules.ai_core.profile_tool_builder import build_profile_tools
from modules.ai_core.tool_executor import ToolExecutor


class FakeApp(object):

    def __init__(self, profile, dataset_active=True, records=None):

        self.profile = profile
        self.line_name = "Test-Line"
        self.dataset = object() if dataset_active else None
        self.applied = {}

        if records is None:
            records = []

        self.filtered = records


def test_profile(profile, dataset_active, records, test_name):

    print("\n" + "=" * 50)
    print("TEST:", test_name)
    print("PROFILE:", profile)

    app = FakeApp(
        profile,
        dataset_active=dataset_active,
        records=records
    )

    context = AppContextProvider(app)

    registry, permissions = build_profile_tools(context)

    executor = ToolExecutor(
        registry,
        permissions
    )

    for tool_name in registry.list_tools():

        result = executor.execute(
            tool_name,
            {},
            channel="desktop"
        )

        print("\nTOOL:", tool_name)
        print("SUCCESS:", result.get("success"))
        print("RESULT:", result.get("result"))
        print("ERROR:", result.get("error"))


# Test 1: No active dataset

test_profile(
    "steel",
    False,
    [],
    "NO ACTIVE DATASET"
)


# Test 2: Active dataset, but no matching records

test_profile(
    "color",
    True,
    [],
    "EMPTY FILTERED DATASET"
)
