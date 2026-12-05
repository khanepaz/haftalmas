
# -*- coding: utf-8 -*-

"""
Color Profile AI Tools

Handlers for Color profile tools.

Python 3.5 compatible.
"""

import math

from modules import analytics
from modules import color_analytics

from modules.ai_core.tool_catalog import get_tool_catalog


COLOR_NUMERIC_FIELDS = (
    "delta_e",
    "gloss",
    "top_thickness",
    "thickness",
    "bend",
    "bend_adhesive",
    "mek",
    "weight_t"
)

COLOR_GROUP_FIELDS = (
    "ral",
    "supplier",
    "grade",
    "thk_band",
    "cause1",
    "cause2"
)

COLOR_METRICS = (
    "tons",
    "coils",
    "downgrade",
    "defect",
    "delta_e",
    "gloss",
    "top_thickness",
    "thickness",
    "bend",
    "bend_adhesive",
    "mek",
    "weight_t"
)


def register_color_tools(
    registry,
    records_provider,
    all_records_provider=None
):

    def get_records_by_scope(scope):

        if scope == "filtered":
            records = records_provider()

        elif scope == "all":
            if all_records_provider is None:
                raise ValueError(
                    "All-records provider is not available."
                )

            records = all_records_provider()

        else:
            raise ValueError(
                "Scope must be filtered or all."
            )

        if records is None:
            return None

        return records

    def valid_number(value):

        if isinstance(value, bool):
            return False

        if not isinstance(value, (int, float)):
            return False

        if value != value:
            return False

        if abs(value) == float("inf"):
            return False

        return True

    # -----------------------------------------------------
    # TOOL: COLOR SUMMARY
    # -----------------------------------------------------

    def get_color_summary(scope="filtered"):

        try:
            records = get_records_by_scope(scope)

        except ValueError as exc:
            return {
                "success": False,
                "error": str(exc)
            }

        if records is None:
            return {
                "success": False,
                "error": "No active dataset."
            }

        if not records:
            return {
                "success": False,
                "error": "No records available.",
                "record_count": 0,
                "scope": scope
            }

        result = {
            "success": True,
            "record_count": len(records),
            "scope": scope,
            "properties": {}
        }

        for field in COLOR_NUMERIC_FIELDS:

            vals = [
                record.get(field)
                for record in records
                if valid_number(record.get(field))
            ]

            stats = analytics.descriptive_stats(vals)

            stats["valid_count"] = len(vals)
            stats["missing_count"] = len(records) - len(vals)

            result["properties"][field] = stats

        return result

    # -----------------------------------------------------
    # TOOL: COLOR PARAMETER ANALYSIS
    # -----------------------------------------------------

    def analyze_color_parameter(
        field,
        analysis="descriptive",
        scope="filtered"
    ):

        if field not in COLOR_NUMERIC_FIELDS:
            return {
                "success": False,
                "error": "Unsupported color parameter: {}".format(
                    field
                )
            }

        if analysis not in ("descriptive", "outliers"):
            return {
                "success": False,
                "error": "Unsupported analysis type."
            }

        try:
            records = get_records_by_scope(scope)

        except ValueError as exc:
            return {
                "success": False,
                "error": str(exc)
            }

        if records is None:
            return {
                "success": False,
                "error": "No active dataset."
            }

        if not records:
            return {
                "success": False,
                "error": "No records available.",
                "record_count": 0,
                "scope": scope
            }

        valid_records = []
        vals = []

        for index, record in enumerate(records):

            value = record.get(field)

            if valid_number(value):
                vals.append(value)
                valid_records.append((index, record, value))

        stats = analytics.descriptive_stats(vals)

        result = {
            "success": True,
            "field": field,
            "analysis": analysis,
            "scope": scope,
            "record_count": len(records),
            "valid_count": len(vals),
            "missing_count": len(records) - len(vals),
            "statistics": stats
        }

        if analysis == "outliers":

            low, high, outlier_values = analytics.iqr_outliers(
                vals
            )

            outlier_records = []

            if low is not None:

                for index, record, value in valid_records:

                    if value < low or value > high:

                        outlier_records.append({
                            "record_index": index,
                            "coil": record.get("coil"),
                            "value": value
                        })

            result["outliers"] = {
                "method": "IQR",
                "multiplier": 1.5,
                "lower_fence": low,
                "upper_fence": high,
                "outlier_count": len(outlier_values),
                "outlier_percentage": (
                    len(outlier_values) * 100.0 / len(vals)
                    if vals else None
                ),
                "records": outlier_records[:100],
                "records_truncated": len(outlier_records) > 100
            }

        return result

    # -----------------------------------------------------
    # TOOL: COLOR GROUP ANALYSIS
    # -----------------------------------------------------

    def analyze_color_by_group(
        group_field,
        metric="tons",
        measure="tons",
        scope="filtered"
    ):

        if group_field not in COLOR_GROUP_FIELDS:
            return {
                "success": False,
                "error": "Unsupported group field."
            }

        if metric not in COLOR_METRICS:
            return {
                "success": False,
                "error": "Unsupported metric."
            }

        if measure not in ("tons", "coils"):
            return {
                "success": False,
                "error": "Measure must be tons or coils."
            }

        try:
            records = get_records_by_scope(scope)

        except ValueError as exc:
            return {
                "success": False,
                "error": str(exc)
            }

        if records is None:
            return {
                "success": False,
                "error": "No active dataset."
            }

        if not records:
            return {
                "success": False,
                "error": "No records available.",
                "record_count": 0,
                "scope": scope
            }

        rows = color_analytics.group_rows(
            records,
            group_field,
            metric,
            measure
        )

        rows = color_analytics.sort_rows(rows)

        groups = []

        for label, value, coil_count, tons in rows:

            groups.append({
                "group": label,
                "value": value,
                "coil_count": coil_count,
                "total_weight_t": tons
            })

        return {
            "success": True,
            "scope": scope,
            "record_count": len(records),
            "group_field": group_field,
            "metric": metric,
            "measure": measure,
            "group_count": len(groups),
            "groups": groups
        }

    # -----------------------------------------------------
    # TOOL: COLOR PARETO
    # -----------------------------------------------------

    def analyze_color_pareto(
        source="cause1",
        measure="tons",
        cause_scope="downgraded",
        scope="filtered"
    ):

        if source not in ("cause1", "cause2", "both"):
            return {
                "success": False,
                "error": "Unsupported cause source."
            }

        if measure not in ("tons", "coils"):
            return {
                "success": False,
                "error": "Measure must be tons or coils."
            }

        if cause_scope not in ("downgraded", "defects"):
            return {
                "success": False,
                "error": "Invalid cause scope."
            }

        try:
            records = get_records_by_scope(scope)

        except ValueError as exc:
            return {
                "success": False,
                "error": str(exc)
            }

        if records is None:
            return {
                "success": False,
                "error": "No active dataset."
            }

        if not records:
            return {
                "success": False,
                "error": "No records available.",
                "record_count": 0,
                "scope": scope
            }

        rows = color_analytics.pareto(
            records,
            source,
            measure,
            cause_scope
        )

        total_value = sum(value for label, value in rows)

        causes = []

        cumulative = 0.0

        for label, value in rows:

            percentage = (
                value * 100.0 / total_value
                if total_value > 0 else None
            )

            if percentage is not None:
                cumulative += percentage

            causes.append({
                "cause": label,
                "value": value,
                "percentage": percentage,
                "cumulative_percentage": (
                    cumulative
                    if percentage is not None else None
                )
            })

        return {
            "success": True,
            "scope": scope,
            "record_count": len(records),
            "source": source,
            "measure": measure,
            "cause_scope": cause_scope,
            "total": total_value,
            "cause_count": len(causes),
            "causes": causes
        }



    # -----------------------------------------------------
    # TOOL: COLOR TIME TREND
    # -----------------------------------------------------

    def analyze_color_trend(
        metric="tons",
        period="month",
        group_field="none",
        measure="tons",
        top_n=6,
        scope="filtered"
    ):

        if metric not in COLOR_METRICS:
            return {
                "success": False,
                "error": "Unsupported metric."
            }

        if period not in ("day", "week", "month"):
            return {
                "success": False,
                "error": "Period must be day, week or month."
            }

        if group_field not in COLOR_GROUP_FIELDS + ("none",):
            return {
                "success": False,
                "error": "Unsupported group field."
            }

        if measure not in ("tons", "coils"):
            return {
                "success": False,
                "error": "Measure must be tons or coils."
            }

        if isinstance(top_n, bool) or not isinstance(top_n, int):
            return {
                "success": False,
                "error": "top_n must be an integer."
            }

        if top_n < 1 or top_n > 12:
            return {
                "success": False,
                "error": "top_n must be between 1 and 12."
            }

        try:
            records = get_records_by_scope(scope)

        except ValueError as exc:
            return {
                "success": False,
                "error": str(exc)
            }

        if records is None:
            return {
                "success": False,
                "error": "No active dataset."
            }

        if not records:
            return {
                "success": False,
                "error": "No records available.",
                "record_count": 0
            }

        split_key = None if group_field == "none" else group_field

        labels, series_rows = color_analytics.period_series(
            records,
            period,
            split_key,
            metric,
            measure,
            top_n
        )

        series = []

        for name, values in series_rows:
            series.append({
                "name": name,
                "values": values
            })

        dated_count = sum(
            1 for record in records
            if record.get("date")
        )

        return {
            "success": True,
            "scope": scope,
            "metric": metric,
            "period": period,
            "group_field": group_field,
            "measure": measure,
            "record_count": len(records),
            "dated_record_count": dated_count,
            "missing_date_count": len(records) - dated_count,
            "period_count": len(labels),
            "labels": labels,
            "series": series
        }

    # -----------------------------------------------------
    # TOOL: COLOR MATRIX
    # -----------------------------------------------------

    def analyze_color_matrix(
        row_field,
        column_field,
        metric="tons",
        measure="tons",
        max_rows=12,
        max_cols=8,
        scope="filtered"
    ):

        if row_field not in COLOR_GROUP_FIELDS:
            return {
                "success": False,
                "error": "Unsupported row field."
            }

        if column_field not in COLOR_GROUP_FIELDS:
            return {
                "success": False,
                "error": "Unsupported column field."
            }

        if metric not in COLOR_METRICS:
            return {
                "success": False,
                "error": "Unsupported metric."
            }

        if measure not in ("tons", "coils"):
            return {
                "success": False,
                "error": "Measure must be tons or coils."
            }

        if isinstance(max_rows, bool) or not isinstance(max_rows, int):
            return {
                "success": False,
                "error": "max_rows must be an integer."
            }

        if isinstance(max_cols, bool) or not isinstance(max_cols, int):
            return {
                "success": False,
                "error": "max_cols must be an integer."
            }

        if max_rows < 1 or max_rows > 20:
            return {
                "success": False,
                "error": "max_rows must be between 1 and 20."
            }

        if max_cols < 1 or max_cols > 12:
            return {
                "success": False,
                "error": "max_cols must be between 1 and 12."
            }

        try:
            records = get_records_by_scope(scope)

        except ValueError as exc:
            return {
                "success": False,
                "error": str(exc)
            }

        if records is None:
            return {
                "success": False,
                "error": "No active dataset."
            }

        if not records:
            return {
                "success": False,
                "error": "No records available.",
                "record_count": 0
            }

        rows, cols, matrix = color_analytics.matrix(
            records,
            row_field,
            column_field,
            metric,
            measure,
            max_rows,
            max_cols
        )

        return {
            "success": True,
            "scope": scope,
            "record_count": len(records),
            "row_field": row_field,
            "column_field": column_field,
            "metric": metric,
            "measure": measure,
            "row_count": len(rows),
            "column_count": len(cols),
            "rows": rows,
            "columns": cols,
            "matrix": matrix
        }

    # -----------------------------------------------------
    # HANDLER MAPPING
    # -----------------------------------------------------

    handlers = {
        "get_color_summary": get_color_summary,

        "analyze_color_trend": analyze_color_trend,
        "analyze_color_matrix": analyze_color_matrix,

        "analyze_color_parameter": analyze_color_parameter,
        "analyze_color_by_group": analyze_color_by_group,
        "analyze_color_pareto": analyze_color_pareto
    }

    # -----------------------------------------------------
    # REGISTER FROM CATALOG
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
