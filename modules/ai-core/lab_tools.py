
# -*- coding: utf-8 -*-

"""
Steel Profile AI Tools

Provides statistical analysis for currently filtered
steel records.

Tool definitions are loaded from tool_catalog.py.
Tool handlers remain in this module.

Python 3.5 compatible.
"""

from modules import analytics

from modules.ai_core.tool_catalog import (
    get_steel_tool_catalog
)


def register_lab_tools(registry, records_provider):

    # -------------------------------------------------
    # Tool 1: Mechanical Summary
    # -------------------------------------------------

    def get_mechanical_summary():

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

        for field in ("ys", "uts", "el"):

            vals = analytics.values(records, field)

            stats = analytics.descriptive_stats(vals)

            stats["valid_count"] = len(vals)
            stats["missing_count"] = len(records) - len(vals)

            result["properties"][field] = stats

        return result

    # -------------------------------------------------
    # Tool 2: Parameter Analysis
    # -------------------------------------------------

    def analyze_parameter(field, analysis):

        allowed_fields = ("ys", "uts", "el")

        allowed_analyses = (
            "descriptive",
            "outliers"
        )

        if field not in allowed_fields:
            return {
                "success": False,
                "error": "Unsupported parameter: {}".format(field)
            }

        if analysis not in allowed_analyses:
            return {
                "success": False,
                "error": "Unsupported analysis: {}".format(analysis)
            }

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

        vals = analytics.values(records, field)

        result = {
            "success": True,
            "parameter": field,
            "analysis": analysis,
            "record_count": len(records),
            "valid_count": len(vals),
            "missing_count": len(records) - len(vals)
        }

        # ---------------------------------------------
        # Descriptive Statistics
        # ---------------------------------------------

        if analysis == "descriptive":

            result["statistics"] = (
                analytics.descriptive_stats(vals)
            )

        # ---------------------------------------------
        # IQR Outlier Detection
        # ---------------------------------------------

        elif analysis == "outliers":

            low, high, outliers = (
                analytics.iqr_outliers(vals)
            )

            result["method"] = "IQR"

            result["outlier_count"] = len(outliers)
            result["outlier_values"] = outliers

            result["lower_fence"] = low
            result["upper_fence"] = high

            if len(vals) < 4:

                result["note"] = (
                    "At least 4 valid values are required "
                    "for IQR outlier detection."
                )

            else:

                result["note"] = (
                    "IQR identifies statistical outliers only. "
                    "It does not establish product nonconformity."
                )

        return result

    # -------------------------------------------------
    # Handler Mapping
    # -------------------------------------------------

    handlers = {
        "get_mechanical_summary": get_mechanical_summary,
        "analyze_parameter": analyze_parameter
    }

    # -------------------------------------------------
    # Register Tools from Catalog
    # -------------------------------------------------

    catalog = get_steel_tool_catalog()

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
