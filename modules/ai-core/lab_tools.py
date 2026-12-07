
# -*- coding: utf-8 -*-

"""
Steel Profile AI Tools

Provides statistical analysis and record querying
for currently filtered steel laboratory records.

Tool definitions are loaded from tool_catalog.py.
Tool handlers remain in this module.

Python 3.5 compatible.
"""

from modules import analytics, color_analytics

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
    # TOOL 4: GROUP ANALYSIS
    # =====================================================

    def analyze_by_group(
        group_field,
        metrics=None,
        scope="filtered",
        include_weight=False
    ):

        allowed_group_fields = (
            "grade",
            "hr_grade",
            "hr_mark",
            "qgrade"
        )

        allowed_metrics = (
            "ys",
            "uts",
            "el",
            "thickness",
            "hr_thickness",
            "reduction"
        )

        if group_field not in allowed_group_fields:
            return {
                "success": False,
                "error": "Unsupported group field: {}".format(
                    group_field
                )
            }

        if metrics is None:
            metrics = ["ys", "uts", "el"]

        if not isinstance(metrics, list):
            return {
                "success": False,
                "error": "Metrics must be a list."
            }

        if not metrics:
            return {
                "success": False,
                "error": "At least one metric is required."
            }

        for metric in metrics:
            if metric not in allowed_metrics:
                return {
                    "success": False,
                    "error": "Unsupported metric: {}".format(
                        metric
                    )
                }

        if not isinstance(include_weight, bool):
            return {
                "success": False,
                "error": "include_weight must be boolean."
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
                "error": "No records available for the selected scope.",
                "record_count": 0,
                "scope": scope
            }

        grouped_records = analytics.group_by(
            records,
            group_field
        )

        groups = []

        for group_label, group_records in grouped_records:

            group_result = {
                "group": group_label,
                "record_count": len(group_records),
                "metrics": {}
            }

            for metric in metrics:

                numeric_values = []

                for record in group_records:

                    value = record.get(metric)

                    if isinstance(value, bool):
                        continue

                    if not isinstance(value, (int, float)):
                        continue

                    if (
                        value != value
                        or abs(value) == float("inf")
                    ):
                        continue

                    numeric_values.append(value)

                stats = analytics.descriptive_stats(
                    numeric_values
                )

                stats["valid_count"] = len(numeric_values)
                stats["missing_count"] = (
                    len(group_records) - len(numeric_values)
                )

                group_result["metrics"][metric] = stats

            if include_weight:

                total_weight = 0.0
                valid_weight_count = 0

                for record in group_records:

                    value = record.get("weight_t")

                    if isinstance(value, bool):
                        continue

                    if not isinstance(value, (int, float)):
                        continue

                    if (
                        value != value
                        or abs(value) == float("inf")
                    ):
                        continue

                    total_weight += value
                    valid_weight_count += 1

                group_result["weight_t"] = total_weight
                group_result["weight_valid_count"] = (
                    valid_weight_count
                )
                group_result["weight_missing_count"] = (
                    len(group_records) - valid_weight_count
                )

            groups.append(group_result)

        return {
            "success": True,
            "scope": scope,
            "group_field": group_field,
            "record_count": len(records),
            "group_count": len(groups),
            "groups": groups
        }


    # =====================================================
    # TOOL: CORRELATION ANALYSIS
    # =====================================================

    def analyze_correlation(
        field_x,
        field_y,
        scope="filtered"
    ):

        allowed_fields = (
            "ys",
            "uts",
            "el",
            "thickness",
            "hr_thickness",
            "reduction"
        )

        if field_x not in allowed_fields:
            return {
                "success": False,
                "error": "Unsupported field_x: {}".format(field_x)
            }

        if field_y not in allowed_fields:
            return {
                "success": False,
                "error": "Unsupported field_y: {}".format(field_y)
            }

        if field_x == field_y:
            return {
                "success": False,
                "error": "Select two different parameters."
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
                "error": "No records available for the selected scope.",
                "record_count": 0,
                "scope": scope
            }

        xs = []
        ys = []

        for record in records:

            x = record.get(field_x)
            y = record.get(field_y)

            if isinstance(x, bool) or isinstance(y, bool):
                continue

            if not isinstance(x, (int, float)):
                continue

            if not isinstance(y, (int, float)):
                continue

            if (
                x != x or y != y
                or abs(x) == float("inf")
                or abs(y) == float("inf")
            ):
                continue

            xs.append(x)
            ys.append(y)

        pair_count = len(xs)

        coefficient = analytics.correlation(xs, ys)

        if coefficient is None:
            if pair_count < 3:
                note = (
                    "At least 3 valid pairs are required."
                )
            else:
                note = (
                    "Correlation cannot be calculated. "
                    "One or both parameters may have zero variance."
                )
        else:
            note = (
                "Pearson correlation measures linear association. "
                "Correlation does not establish causation."
            )

        return {
            "success": True,
            "method": "Pearson",
            "field_x": field_x,
            "field_y": field_y,
            "scope": scope,
            "record_count": len(records),
            "valid_pair_count": pair_count,
            "excluded_pair_count": len(records) - pair_count,
            "correlation_coefficient": coefficient,
            "note": note
        }


    # =====================================================
    # TOOL: CORRELATION MATRIX
    # =====================================================

    def analyze_correlation_matrix(
        fields=None,
        scope="filtered"
    ):

        allowed_fields = (
            "ys",
            "uts",
            "el",
            "thickness",
            "hr_thickness",
            "reduction"
        )

        if fields is None:
            fields = list(allowed_fields)

        if not isinstance(fields, list):
            return {
                "success": False,
                "error": "Fields must be a list."
            }

        if len(fields) < 2:
            return {
                "success": False,
                "error": "At least two fields are required."
            }

        if len(fields) > len(allowed_fields):
            return {
                "success": False,
                "error": "Too many fields selected."
            }

        if len(set(fields)) != len(fields):
            return {
                "success": False,
                "error": "Duplicate fields are not allowed."
            }

        for field in fields:
            if field not in allowed_fields:
                return {
                    "success": False,
                    "error": "Unsupported field: {}".format(field)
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
                "error": "No records available for the selected scope.",
                "record_count": 0,
                "scope": scope
            }

        matrix = []

        for field_x in fields:

            row = {
                "field": field_x,
                "values": []
            }

            for field_y in fields:

                xs = []
                ys = []

                for record in records:

                    x = record.get(field_x)
                    y = record.get(field_y)

                    if isinstance(x, bool) or isinstance(y, bool):
                        continue

                    if not isinstance(x, (int, float)):
                        continue

                    if not isinstance(y, (int, float)):
                        continue

                    if (
                        x != x or y != y
                        or abs(x) == float("inf")
                        or abs(y) == float("inf")
                    ):
                        continue

                    xs.append(x)
                    ys.append(y)

                coefficient = analytics.correlation(
                    xs,
                    ys
                )

                row["values"].append({
                    "field": field_y,
                    "coefficient": coefficient,
                    "valid_pair_count": len(xs),
                    "excluded_pair_count": (
                        len(records) - len(xs)
                    )
                })

            matrix.append(row)

        return {
            "success": True,
            "method": "Pearson",
            "scope": scope,
            "record_count": len(records),
            "fields": fields,
            "field_count": len(fields),
            "matrix": matrix,
            "note": (
                "Pearson correlation measures linear association. "
                "Correlation does not establish causation. "
                "Each matrix cell uses its own valid paired records."
            )
        }


    # =====================================================
    # TOOL: STEEL TIME SERIES ANALYSIS
    # =====================================================

    def analyze_steel_trend(
        metric,
        period="month",
        group_field="none",
        measure="tons",
        top_n=6,
        scope="filtered"
    ):

        allowed_metrics = (
            "ys",
            "uts",
            "el",
            "thickness",
            "hr_thickness",
            "reduction"
        )

        allowed_group_fields = (
            "none",
            "grade",
            "hr_grade",
            "hr_mark",
            "qgrade"
        )

        if metric not in allowed_metrics:
            return {
                "success": False,
                "error": "Unsupported metric: {}".format(metric)
            }

        if period not in ("day", "week", "month"):
            return {
                "success": False,
                "error": "Unsupported period."
            }

        if group_field not in allowed_group_fields:
            return {
                "success": False,
                "error": "Unsupported group field."
            }

        if measure not in ("tons", "coils"):
            return {
                "success": False,
                "error": "Measure must be tons or coils."
            }

        if (
            not isinstance(top_n, int)
            or isinstance(top_n, bool)
            or top_n < 1
            or top_n > 12
        ):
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

        split_key = (
            None if group_field == "none"
            else group_field
        )

        labels, series_rows = (
            color_analytics.period_series(
                records,
                period,
                split_key,
                metric,
                measure,
                top_n,
                weight_field="weight_t"
            )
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
            "aggregation_method": "weighted_by_weight_t",
            "group_field": group_field,
            "measure": measure,
            "record_count": len(records),
            "dated_record_count": dated_count,
            "missing_date_count": (
                len(records) - dated_count
            ),
            "period_count": len(labels),
            "labels": labels,
            "series": series
        }


    # =====================================================
    # TOOL: STEEL PARETO ANALYSIS
    # =====================================================

    def analyze_steel_pareto(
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

        total_value = sum(
            value for label, value in rows
        )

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



    # =====================================================
    # TOOL: STEEL QUALITY ANALYSIS
    # =====================================================

    def analyze_steel_quality(
        group_field=None,
        scope="filtered"
    ):

        allowed_group_fields = (
            "grade",
            "hr_grade",
            "hr_mark",
            "qgrade"
        )

        if (
            group_field is not None
            and group_field not in allowed_group_fields
        ):
            return {
                "success": False,
                "error": "Unsupported group field: {}".format(
                    group_field
                )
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
                "error": (
                    "No records available for the selected scope."
                ),
                "record_count": 0,
                "scope": scope
            }

        total_coils = len(records)
        total_tons = color_analytics.total(
            records,
            "tons"
        )

        downgraded_records = [
            record for record in records
            if record.get("downgraded")
        ]

        defect_records = [
            record for record in records
            if record.get("defect")
        ]

        result = {
            "success": True,
            "scope": scope,
            "record_count": len(records),

            "totals": {
                "coils": total_coils,
                "tons": total_tons
            },

            "quality": {
                "downgraded": {
                    "coils": {
                        "count": len(downgraded_records),
                        "percentage": (
                            color_analytics.downgrade_pct(
                                records,
                                "coils"
                            )
                        )
                    },
                    "tons": {
                        "amount": color_analytics.total(
                            downgraded_records,
                            "tons"
                        ),
                        "percentage": (
                            color_analytics.downgrade_pct(
                                records,
                                "tons"
                            )
                        )
                    }
                },

                "defects": {
                    "coils": {
                        "count": len(defect_records),
                        "percentage": (
                            color_analytics.defect_pct(
                                records,
                                "coils"
                            )
                        )
                    },
                    "tons": {
                        "amount": color_analytics.total(
                            defect_records,
                            "tons"
                        ),
                        "percentage": (
                            color_analytics.defect_pct(
                                records,
                                "tons"
                            )
                        )
                    }
                }
            }
        }

        # ---------------------------------------------
        # Optional Group Analysis
        # ---------------------------------------------

        if group_field is not None:

            grouped = {}

            for metric in ("downgrade", "defect"):

                for measure in ("coils", "tons"):

                    rows = color_analytics.group_rows(
                        records,
                        group_field,
                        metric,
                        measure
                    )

                    for label, percentage, coils, tons in rows:

                        if label not in grouped:
                            grouped[label] = {
                                "group": label,
                                "record_count": coils,
                                "total_tons": tons
                            }

                        key = (
                            metric
                            + "_percentage_"
                            + measure
                        )

                        grouped[label][key] = percentage

            result["group_field"] = group_field
            result["group_count"] = len(grouped)
            result["groups"] = list(grouped.values())

        return result


    # =====================================================
    # HANDLER MAPPING
    # =====================================================

    handlers = {

        "get_mechanical_summary": get_mechanical_summary,
        "analyze_steel_trend": analyze_steel_trend,
        "analyze_steel_pareto": analyze_steel_pareto,
        "analyze_steel_quality": analyze_steel_quality,
        "analyze_parameter": analyze_parameter,
        "analyze_correlation": analyze_correlation,
        "analyze_correlation_matrix": analyze_correlation_matrix,

        "analyze_by_group": analyze_by_group,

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
