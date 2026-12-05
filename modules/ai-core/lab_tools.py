
# -*- coding: utf-8 -*-

"""
Steel Profile AI Tools

Provides statistical analysis and record querying
for currently filtered steel laboratory records.

Tool definitions are loaded from tool_catalog.py.
Tool handlers remain in this module.

Python 3.5 compatible.
"""

from modules import analytics

from modules.ai_core.tool_catalog import (
    get_steel_tool_catalog
)


def register_lab_tools(
    registry,
    records_provider,
    all_records_provider=None
):
    def get_records_by_scope(scope):

        if scope not in ("filtered", "all"):
            raise ValueError(
                "Scope must be 'filtered' or 'all'."
            )

        if scope == "all":

            if all_records_provider is None:
                raise ValueError(
                    "All records provider is not available."
                )

            return all_records_provider()

        return records_provider()

    # =====================================================
    # TOOL 1: MECHANICAL SUMMARY
    # =====================================================

    def get_mechanical_summary(scope="filtered"):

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

        if len(records) == 0:
            return {
                "success": False,
                "error": "No records available for the selected scope.",
                "record_count": 0,
                "scope": scope
            }

        result = {
            "success": True,
            "scope": scope,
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
    # =====================================================
    # TOOL 2: PARAMETER ANALYSIS
    # =====================================================

    def analyze_parameter(
        field,
        analysis,
        scope="filtered"
    ):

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
            "scope": scope,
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

    # =====================================================
    # TOOL 3: QUERY LAB RECORDS
    # =====================================================

    def query_lab_records(
        coil=None,
        grade=None,
        hr_grade=None,
        hr_mark=None,
        qgrade=None,
        field=None,
        min_value=None,
        max_value=None,
        numeric_filters=None,
        sort_by=None,
        sort_order="asc",
        limit=20
    ):

        records = records_provider()

        if records is None:
            return {
                "success": False,
                "error": "No active dataset."
            }

        if not isinstance(limit, int) or isinstance(limit, bool):
            return {
                "success": False,
                "error": "Limit must be an integer."
            }

        if limit < 1 or limit > 50:
            return {
                "success": False,
                "error": "Limit must be between 1 and 50."
            }

        numeric_fields = (
            "ys",
            "uts",
            "el",
            "thickness",
            "hr_thickness",
            "reduction"
        )

        sort_fields = (
            "coil",
            "date",
            "ys",
            "uts",
            "el",
            "thickness",
            "hr_thickness",
            "reduction"
        )

        # ---------------------------------------------
        # Prepare Numeric Filters
        # ---------------------------------------------

        active_numeric_filters = []

        # Legacy filter compatibility

        if field is not None:

            if field not in numeric_fields:
                return {
                    "success": False,
                    "error": "Unsupported numeric field."
                }

            if min_value is None and max_value is None:
                return {
                    "success": False,
                    "error": (
                        "Provide min_value or max_value "
                        "when field is specified."
                    )
                }

            active_numeric_filters.append({
                "field": field,
                "min": min_value,
                "max": max_value
            })

        elif min_value is not None or max_value is not None:

            return {
                "success": False,
                "error": (
                    "A numeric field is required "
                    "for range filtering."
                )
            }

        # New multiple numeric filters

        if numeric_filters is None:
            numeric_filters = []

        if not isinstance(numeric_filters, list):
            return {
                "success": False,
                "error": "numeric_filters must be a list."
            }

        for item in numeric_filters:

            if not isinstance(item, dict):
                return {
                    "success": False,
                    "error": "Each numeric filter must be an object."
                }

            if set(item.keys()) - set(("field", "min", "max")):
                return {
                    "success": False,
                    "error": "Unsupported numeric filter property."
                }

            filter_field = item.get("field")
            filter_min = item.get("min")
            filter_max = item.get("max")

            if filter_field not in numeric_fields:
                return {
                    "success": False,
                    "error": "Unsupported numeric field."
                }

            if filter_min is None and filter_max is None:
                return {
                    "success": False,
                    "error": (
                        "Each numeric filter must have "
                        "a minimum or maximum value."
                    )
                }

            # Validate numeric boundaries

            for boundary in (filter_min, filter_max):

                if boundary is None:
                    continue

                if isinstance(boundary, bool):
                    return {
                        "success": False,
                        "error": "Numeric boundaries must be numbers."
                    }

                if not isinstance(boundary, (int, float)):
                    return {
                        "success": False,
                        "error": "Numeric boundaries must be numbers."
                    }

                if (
                    boundary != boundary
                    or abs(boundary) == float("inf")
                ):
                    return {
                        "success": False,
                        "error": "Numeric boundaries must be finite."
                    }

            if (
                filter_min is not None
                and filter_max is not None
                and filter_min > filter_max
            ):
                return {
                    "success": False,
                    "error": "Minimum value exceeds maximum value."
                }

            active_numeric_filters.append({
                "field": filter_field,
                "min": filter_min,
                "max": filter_max
            })

        # ---------------------------------------------
        # Validate Sorting
        # ---------------------------------------------

        if sort_order not in ("asc", "desc"):
            return {
                "success": False,
                "error": "Invalid sort order."
            }

        if sort_by is not None and sort_by not in sort_fields:
            return {
                "success": False,
                "error": "Unsupported sort field."
            }

        # ---------------------------------------------
        # Apply Exact Text Filters
        # ---------------------------------------------

        filters = {
            "coil": coil,
            "grade": grade,
            "hr_grade": hr_grade,
            "hr_mark": hr_mark,
            "qgrade": qgrade
        }

        matched = []

        for record in records:

            valid = True

            for key, expected in filters.items():

                if expected is None:
                    continue

                actual = record.get(key)

                if actual is None:
                    valid = False
                    break

                if str(actual).strip().lower() != (
                    str(expected).strip().lower()
                ):
                    valid = False
                    break

            if not valid:
                continue

            # -----------------------------------------
            # Apply All Numeric Filters (AND Logic)
            # -----------------------------------------

            for numeric_filter in active_numeric_filters:

                filter_field = numeric_filter["field"]
                filter_min = numeric_filter["min"]
                filter_max = numeric_filter["max"]

                value = record.get(filter_field)

                if value is None:
                    valid = False
                    break

                try:
                    value = float(value)
                except (TypeError, ValueError):
                    valid = False
                    break

                if (
                    value != value
                    or abs(value) == float("inf")
                ):
                    valid = False
                    break

                if filter_min is not None and value < filter_min:
                    valid = False
                    break

                if filter_max is not None and value > filter_max:
                    valid = False
                    break

            if valid:
                matched.append(record)

        # ---------------------------------------------
        # Sort Records
        # Missing and invalid values always stay last
        # ---------------------------------------------

        if sort_by is not None:

            present = []
            missing = []

            if sort_by in ("coil", "date"):

                for record in matched:

                    value = record.get(sort_by)

                    if value is None or str(value).strip() == "":
                        missing.append(record)
                    else:
                        present.append(record)

                present.sort(
                    key=lambda r: str(
                        r.get(sort_by)
                    ).lower(),
                    reverse=(sort_order == "desc")
                )

            else:

                for record in matched:

                    value = record.get(sort_by)

                    try:
                        numeric_value = float(value)

                        if (
                            numeric_value != numeric_value
                            or abs(numeric_value) == float("inf")
                        ):
                            missing.append(record)
                        else:
                            present.append(
                                (numeric_value, record)
                            )

                    except (TypeError, ValueError):
                        missing.append(record)

                present.sort(
                    key=lambda item: item[0],
                    reverse=(sort_order == "desc")
                )

                present = [
                    item[1] for item in present
                ]

            matched = present + missing

        # ---------------------------------------------
        # Prepare Output
        # ---------------------------------------------

        total_count = len(matched)

        selected = matched[:limit]

        output_fields = (
            "_row",
            "coil",
            "date",
            "grade",
            "hr_grade",
            "hr_mark",
            "qgrade",
            "ys",
            "uts",
            "el",
            "thickness",
            "hr_thickness",
            "reduction",
            "weight_t",
            "cause1",
            "cause2"
        )

        output_records = []

        for record in selected:

            item = {}

            for key in output_fields:
                item[key] = record.get(key)

            output_records.append(item)

        return {
            "success": True,
            "record_count": total_count,
            "returned_count": len(output_records),
            "limit": limit,
            "truncated": total_count > limit,
            "sort_by": sort_by,
            "sort_order": sort_order,
            "records": output_records
        }

    # =====================================================
    # HANDLER MAPPING
    # =====================================================

    handlers = {

        "get_mechanical_summary": get_mechanical_summary,

        "analyze_parameter": analyze_parameter,

        "query_lab_records": query_lab_records

    }

    # =====================================================
    # REGISTER TOOLS FROM CATALOG
    # =====================================================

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
