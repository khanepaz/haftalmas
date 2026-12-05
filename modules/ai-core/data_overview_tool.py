
# -*- coding: utf-8 -*-

"""
Data Overview Tool
Provides an overview of the records available to the AI Agent.
Python 3.5 compatible.
"""

from modules import profiles


def register_data_overview_tool(registry, context):

    def get_data_overview():

        profile = context.get_profile()

        filtered_records = list(
            context.get_records() or []
        )

        # Get the complete dataset when available.

        if hasattr(context, "get_all_records"):
            all_records = list(
                context.get_all_records() or []
            )
        else:
            all_records = list(filtered_records)

        # Get rejected record count when available.

        rejected_records = None

        if hasattr(context, "get_rejected_records"):
            rejected_records = context.get_rejected_records()

        fields = list(
            profiles.FIELDS.get(profile, [])
        )

        # Remove fields that have no actual values
        # in the filtered records.

        fields = [
            field for field in fields
            if any(
                field in record and
                record.get(field) not in (None, "")
                for record in filtered_records
            )
        ]

        # Detect additional weight fields.

        for field in ("weight_t", "weight"):

            if any(
                field in record and
                record.get(field) not in (None, "")
                for record in filtered_records
            ):

                if field not in fields:
                    fields.append(field)

        field_stats = {}

        for field in fields:

            valid_count = 0

            for record in filtered_records:

                value = record.get(field)

                if value is not None and value != "":
                    valid_count += 1

            field_stats[field] = {
                "valid_count": valid_count,
                "missing_count": (
                    len(filtered_records) - valid_count
                )
            }

        dates = [
            record.get("date")
            for record in filtered_records
            if record.get("date")
        ]

        date_range = {
            "from": min(dates) if dates else None,
            "to": max(dates) if dates else None
        }

        return {
            "success": True,
            "profile": profile,

            "total_records": len(all_records),
            "filtered_records": len(filtered_records),
            "record_count": len(filtered_records),

            "rejected_records": rejected_records,

            "date_range": date_range,
            "fields": field_stats,

            "has_weight": (
                "weight_t" in fields or
                "weight" in fields
            ),

            "data_scope": "filtered_records"
        }

    registry.register_tool(
        name="get_data_overview",
        description=(
            "Get an overview of the active dataset and its "
            "filtered records, including total record count, "
            "filtered count, date range, available fields "
            "and missing value counts."
        ),
        parameters={
            "type": "object",
            "properties": {},
            "required": []
        },
        handler=get_data_overview
    )

    return registry
