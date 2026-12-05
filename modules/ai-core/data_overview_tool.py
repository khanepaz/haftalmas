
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

        records = list(
            context.get_records() or []
        )

        fields = list(
            profiles.FIELDS.get(profile, [])
        )

        # Remove fields that have no actual values.

        fields = [
            field for field in fields
            if any(
                field in record and
                record.get(field) not in (None, "")
                for record in records
            )
        ]

        # Detect additional weight fields.

        for field in ("weight_t", "weight"):
            if any(
                field in record and
                record.get(field) not in (None, "")
                for record in records
        ):
                if field not in fields:
                    fields.append(field)

        field_stats = {}

        for field in fields:

            valid_count = 0

            for record in records:
                value = record.get(field)

                if value is not None and value != "":
                    valid_count += 1

            field_stats[field] = {
                "valid_count": valid_count,
                "missing_count": len(records) - valid_count
            }

        dates = [
            record.get("date")
            for record in records
            if record.get("date")
        ]

        date_range = {
            "from": min(dates) if dates else None,
            "to": max(dates) if dates else None
        }

        return {
            "success": True,
            "profile": profile,

            # These are the records currently available
            # through RequestContext, not necessarily
            # the complete original dataset.

            "record_count": len(records),
            "filtered_records": len(records),

            # Not available in the current RequestContext.
            "total_records": None,
            "rejected_records": None,

            "date_range": date_range,
            "fields": field_stats,

            "has_weight": (
                "weight_t" in fields or
                "weight" in fields
            ),

            "data_scope": "current_records"
        }

    registry.register_tool(
        name="get_data_overview",
        description=(
            "Get an overview of the records currently available "
            "to the AI Agent, including profile, record count, "
            "date range, available fields and missing value counts."
        ),
        parameters={
            "type": "object",
            "properties": {},
            "required": []
        },
        handler=get_data_overview
    )

    return registry
