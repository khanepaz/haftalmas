
# -*- coding: utf-8 -*-

"""
Color Profile AI Tools
Provides statistical summaries for color profile records.
Python 3.5 compatible.
"""

from modules import analytics


def register_color_tools(registry, records_provider):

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
                "error": "No records match the current filters."
            }

        result = {
            "success": True,
            "record_count": len(records),
            "properties": {}
        }

        for field in ("delta_e", "gloss", "top_thickness"):

            vals = analytics.values(records, field)

            result["properties"][field] = (
                analytics.descriptive_stats(vals)
            )

        return result

    registry.register_tool(
        name="get_color_summary",
        description=(
            "Get descriptive statistics of Delta E, Gloss "
            "and Top Thickness from the currently filtered "
            "color profile records."
        ),
        parameters={
            "type": "object",
            "properties": {},
            "required": []
        },
        handler=get_color_summary
    )

    return registry
