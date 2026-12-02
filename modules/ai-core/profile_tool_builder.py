
# -*- coding: utf-8 -*-

"""
Profile Tool Builder
Builds AI tool registry based on active application profile.
Python 3.5 compatible.
"""

from modules.ai_core.tool_registry import ToolRegistry
from modules.ai_core.tool_permissions import ToolPermissionManager

from modules.ai_core.lab_tools import register_lab_tools
from modules.ai_core.color_tools import register_color_tools


def build_profile_tools(context):

    profile = context.get_profile()

    registry = ToolRegistry()
    permissions = ToolPermissionManager()

    records_provider = context.get_records

    if profile == "steel":

        register_lab_tools(
            registry,
            records_provider
        )

        permissions.set_policy(
            "get_mechanical_summary",
            enabled=True,
            allowed_channels=["desktop"]
        )

        # Permission for parameter analysis tool.

        permissions.set_policy(
            "analyze_parameter",
            enabled=True,
            allowed_channels=["desktop"]
        )

    elif profile == "color":

        register_color_tools(
            registry,
            records_provider
        )

        permissions.set_policy(
            "get_color_summary",
            enabled=True,
            allowed_channels=["desktop"]
        )

    else:

        raise ValueError(
            "Unsupported application profile: {}".format(profile)
        )

    return registry, permissions
