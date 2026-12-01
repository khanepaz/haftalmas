# -*- coding: utf-8 -*-

from modules import analytics


def register_lab_tools(registry, records_provider):

    def get_mechanical_summary():

        records = records_provider()

        if records is None:
            return {
                "success": False,
                "error": "No active dataset."
            }

        result = {
            "success": True,
            "record_count": len(records),
            "properties": {}
        }

        for field in ("ys", "uts", "el"):
            vals = analytics.values(records, field)

            result["properties"][field] = (
                analytics.descriptive_stats(vals)
            )

        return result

    registry.register_tool(
        name="get_mechanical_summary",
        description=(
            "Get descriptive statistics of YS, UTS and EL "
            "from the currently filtered steel records."
        ),
        parameters={
            "type": "object",
            "properties": {},
            "required": []
        },
        handler=get_mechanical_summary
    )

    return registry