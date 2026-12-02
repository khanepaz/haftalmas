
# -*- coding: utf-8 -*-

"""
Color Profile AI Tools
Provides statistical summaries for currently filtered color records.
Python 3.5 compatible.
"""

from modules import analytics


def register_color_tools(registry, records_provider):

    def get_color_summary():

        records = records_provider()

        # No active dataset.

        if records is None:
            return {
                "success": False,
                "error": "No active dataset."
            }

        # Dataset exists, but filters returned no records.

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

        # Calculate statistics for each color property.

        for field in ("delta_e", "gloss", "top_thickness"):

            vals = analytics.values(records, field)

            stats = analytics.descriptive_stats(vals)

            # Explicit data quality information.

            stats["valid_count"] = len(vals)

            stats["missing_count"] = (
                len(records) - len(vals)
            )

            result["properties"][field] = stats

        return result

    registry.register_tool(
        name="get_color_summary",
        description=(
            "Get descriptive statistics of Delta E, Gloss "
            "and Top Thickness from the currently filtered "
            "color profile records. The result includes "
            "total record count, valid count and missing "
            "count for each property."
        ),
        parameters={
            "type": "object",
            "properties": {},
            "required": []
        },
        handler=get_color_summary
    )

    return registry
