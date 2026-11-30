# -*- coding: utf-8 -*-

import os
import sys
import unittest

PROJECT_ROOT = os.path.dirname(
    os.path.dirname(os.path.abspath(__file__))
)

if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from modules.ai_core.tool_permissions import (
    ToolPermissionManager,
    ToolPermissionError
)


class ToolPermissionTest(unittest.TestCase):

    def setUp(self):

        self.permissions = ToolPermissionManager()

    def test_allowed_desktop(self):

        self.permissions.set_policy(
            "analyze_trend",
            enabled=True,
            allowed_channels=["desktop"]
        )

        self.assertTrue(
            self.permissions.is_allowed(
                "analyze_trend",
                "desktop"
            )
        )

        print("ALLOWED DESKTOP TEST PASSED")

    def test_disallowed_bale(self):

        self.permissions.set_policy(
            "analyze_trend",
            enabled=True,
            allowed_channels=["desktop"]
        )

        self.assertFalse(
            self.permissions.is_allowed(
                "analyze_trend",
                "bale"
            )
        )

        print("DISALLOWED BALE TEST PASSED")

    def test_disabled_tool(self):

        self.permissions.set_policy(
            "analyze_trend",
            enabled=False,
            allowed_channels=["desktop", "bale"]
        )

        self.assertFalse(
            self.permissions.is_allowed(
                "analyze_trend",
                "desktop"
            )
        )

        print("DISABLED TOOL TEST PASSED")

    def test_unknown_tool_default_denied(self):

        self.assertFalse(
            self.permissions.is_allowed(
                "unknown_tool",
                "desktop"
            )
        )

        print("UNKNOWN TOOL DENIED TEST PASSED")

    def test_invalid_channel(self):

        with self.assertRaises(ToolPermissionError):

            self.permissions.is_allowed(
                "analyze_trend",
                "unknown_channel"
            )

        print("INVALID CHANNEL TEST PASSED")

    def test_check_permission(self):

        self.permissions.set_policy(
            "get_data_overview",
            enabled=True,
            allowed_channels=["desktop", "bale"]
        )

        self.assertTrue(
            self.permissions.check_permission(
                "get_data_overview",
                "desktop"
            )
        )

        with self.assertRaises(ToolPermissionError):

            self.permissions.check_permission(
                "get_data_overview",
                "unknown_channel"
            )

        print("CHECK PERMISSION TEST PASSED")

    def test_remove_policy(self):

        self.permissions.set_policy(
            "analyze_trend",
            enabled=True,
            allowed_channels=["desktop"]
        )

        self.permissions.remove_policy(
            "analyze_trend"
        )

        self.assertFalse(
            self.permissions.is_allowed(
                "analyze_trend",
                "desktop"
            )
        )

        print("REMOVE POLICY TEST PASSED")

    def test_invalid_policy(self):

        with self.assertRaises(ValueError):

            self.permissions.set_policy(
                "analyze_trend",
                enabled="yes",
                allowed_channels=["desktop"]
            )

        with self.assertRaises(ValueError):

            self.permissions.set_policy(
                "analyze_trend",
                enabled=True,
                allowed_channels=["unknown"]
            )

        print("INVALID POLICY TEST PASSED")


if __name__ == "__main__":
    unittest.main()