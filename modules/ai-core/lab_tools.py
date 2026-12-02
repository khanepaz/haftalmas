
# -*- coding: utf-8 -*-

"""
Steel Profile AI Tools
Provides statistical analysis for currently filtered steel records.
Python 3.5 compatible.
"""

from modules import analytics


def register_lab_tools(registry, records_provider):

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

        print("AI TOOL RAW RESULT:", result)

        return result

    def analyze_parameter(field, analysis):

        allowed_fields = ("ys", "uts", "el")
        allowed_analyses = ("descriptive", "outliers")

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

        if analysis == "descriptive":

            result["statistics"] = analytics.descriptive_stats(vals)

        elif analysis == "outliers":

            low, high, outliers = analytics.iqr_outliers(vals)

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

    registry.register_tool(
        name="get_mechanical_summary",
        description=(
            "Get descriptive statistics of YS, UTS and EL "
            "from the currently filtered steel records. "
            "The result includes total record count, valid "
            "count and missing count for each property."
        ),
        parameters={
            "type": "object",
            "properties": {},
            "required": []
        },
        handler=get_mechanical_summary
    )

    registry.register_tool(
        name="analyze_parameter",
        description=(
            "Analyze one mechanical parameter from the currently "
            "filtered steel records. Supported parameters: ys, uts, el. "
            "Supported analyses: descriptive, outliers. "
            "Use descriptive for statistical summary and outliers "
            "for IQR statistical outlier detection."
        ),
        parameters={
            "type": "object",
            "properties": {
                "field": {
                    "type": "string",
                    "enum": ["ys", "uts", "el"]
                },
                "analysis": {
                    "type": "string",
                    "enum": ["descriptive", "outliers"]
                }
            },
            "required": ["field", "analysis"]
        },
        handler=analyze_parameter
    )

    return registry
