
# -*- coding: utf-8 -*-

from modules.ai_core.app_context import AppContextProvider
from modules.ai_core.profile_tool_builder import build_profile_tools
from modules.ai_core.tool_executor import ToolExecutor


class FakeApp(object):

    def __init__(self, profile):

        self.profile = profile
        self.line_name = "Test-Line"
        self.dataset = object()
        self.applied = {}

        self.filtered = [
            {
                "ys": 300,
                "uts": 400,
                "el": 25,
                "delta_e": 0.8,
                "gloss": 65,
                "top_thickness": 18
            },
            {
                "ys": 320,
                "uts": 420,
                "el": 30,
                "delta_e": 1.2,
                "gloss": 70,
                "top_thickness": 20
            }
        ]


def test_profile(profile):

    print("\n" + "=" * 40)
    print("PROFILE:", profile)

    app = FakeApp(profile)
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


test_profile("steel")
test_profile("color")
