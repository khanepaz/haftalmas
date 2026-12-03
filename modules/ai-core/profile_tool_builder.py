
# -*- coding: utf-8 -*-

"""
Profile Tool Builder

Builds tool registry and permissions
based on the active application profile.

Python 3.5 compatible.
"""

from modules.ai_core.tool_registry import ToolRegistry
from modules.ai_core.tool_permissions import ToolPermissionManager

from modules.ai_core.tool_catalog import (
    get_tool_catalog
)

from modules.ai_core.lab_tools import register_lab_tools
from modules.ai_core.color_tools import register_color_tools


def build_profile_tools(context):

    profile = context.get_profile()

    registry = ToolRegistry()
    permissions = ToolPermissionManager()

    records_provider = context.get_records

    # -----------------------------------------------------
    # Load Profile Tools from Central Catalog
    # -----------------------------------------------------

    catalog = get_tool_catalog(
        profile=profile
    )

    if not catalog:
        raise ValueError(
            "No tools registered for profile: {}".format(
                profile
            )
        )

    # -----------------------------------------------------
    # Register Profile Handlers
    # -----------------------------------------------------

    if profile == "steel":

        register_lab_tools(
            registry,
            records_provider
        )

    elif profile == "color":

        register_color_tools(
            registry,
            records_provider
        )

    else:

        raise ValueError(
            "Unsupported profile: {}".format(profile)
        )

    # -----------------------------------------------------
    # Configure Permissions from Catalog
    # -----------------------------------------------------

    for tool_definition in catalog:

        permissions.set_policy(
            tool_definition["name"],
            enabled=True,
            allowed_channels=["desktop"]
        )

    return registry, permissions
