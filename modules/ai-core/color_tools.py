
# -*- coding: utf-8 -*-

"""
Color Profile AI Tools

Handlers for Color profile tools.

Tool definitions are loaded from tool_catalog.py.

Python 3.5 compatible.
"""

from modules import analytics

from modules.ai_core.tool_catalog import (
    get_tool_catalog
)


def register_color_tools(registry, records_provider):

    # -----------------------------------------------------
    # Handler: Color Summary
    # -----------------------------------------------------

    def get_color_summary():

        records = records_provider()

        if records is None:
            return {
                "success": False,
                "error": "No active dataset."
            }

        if len(records) == 0:
            return {
                "success": False,
                "error": "No records match the current filters.",
                "record_count": 0
            }

        result = {
            "success": True,
            "record_count": len(records),
            "properties": {}
        }

        for field in ("delta_e", "gloss", "top_thickness"):

            vals = analytics.values(records, field)

            stats = analytics.descriptive_stats(vals)

            stats["valid_count"] = len(vals)
            stats["missing_count"] = len(records) - len(vals)

            result["properties"][field] = stats

        return result

    # -----------------------------------------------------
    # Handler Mapping
    # -----------------------------------------------------

    handlers = {
        "get_color_summary": get_color_summary
    }

    # -----------------------------------------------------
    # Register from Catalog
    # -----------------------------------------------------

    catalog = get_tool_catalog(
        profile="color"
    )

    for tool_definition in catalog:

        handler_key = tool_definition["handler_key"]

        handler = handlers.get(handler_key)

        if handler is None:
            raise ValueError(
                "No handler found for tool: {}".format(
                    handler_key
                )
            )

        registry.register_tool(
            name=tool_definition["name"],
            description=tool_definition["description"],
            parameters=tool_definition["parameters"],
            handler=handler
        )

    return registry
