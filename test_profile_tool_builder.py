
# -*- coding: utf-8 -*-

from modules.ai_core.app_context import AppContextProvider
from modules.ai_core.profile_tool_builder import build_profile_tools


class FakeApp(object):

    def __init__(self, profile):

        self.profile = profile
        self.line_name = "Test-Line"

        self.dataset = object()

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

        self.applied = {}


def test_profile(profile):

    print("\nPROFILE:", profile)

    app = FakeApp(profile)
    context = AppContextProvider(app)

    registry, permissions = build_profile_tools(context)

    print("REGISTERED TOOLS:", registry.list_tools())

    for tool_name in registry.list_tools():

        print(
            "PERMISSION:",
            tool_name,
            permissions.is_allowed(tool_name, "desktop")
        )


test_profile("steel")
test_profile("color")
