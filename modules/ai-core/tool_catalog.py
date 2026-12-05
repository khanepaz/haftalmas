
# -*- coding: utf-8 -*-

"""
HAFT ALMAS AI - Tool Catalog

Central catalog for all AI Agent tools.

Supports:
- Profile-based organization
- Category-based organization
- Tool filtering
- Independent copies of definitions

Python 3.5 compatible.
"""

from copy import deepcopy


TOOL_CATALOG = [

    # =====================================================
    # STEEL / MECHANICAL
    # =====================================================



    {
        "name": "get_mechanical_summary",
        "profile": "steel",
        "category": "mechanical",

        "description": (
            "Get descriptive statistics of YS, UTS and EL. "
            "Use scope='filtered' for currently filtered records "
            "or scope='all' for the complete loaded dataset. "
            "Default scope is filtered."
        ),

        "parameters": {
            "type": "object",
            "properties": {

                "scope": {
                    "type": "string",
                    "enum": ["filtered", "all"],
                    "description": (
                        "Use filtered for current filtered records "
                        "or all for the complete loaded dataset."
                    )
                }

            },
            "required": [],
            "additionalProperties": False
        },

        "handler_key": "get_mechanical_summary"
    },

    {
        "name": "analyze_parameter",
        "profile": "steel",
        "category": "mechanical",

        "description": (
            "Analyze one mechanical parameter. "
            "Supported parameters: ys, uts, el. "
            "Supported analyses: descriptive, outliers. "
            "Use scope='filtered' for currently filtered records "
            "or scope='all' for the complete loaded dataset. "
            "Default scope is filtered."
        ),

        "parameters": {
            "type": "object",
            "properties": {

                "field": {
                    "type": "string",
                    "enum": ["ys", "uts", "el"]
                },

                "analysis": {
                    "type": "string",
                    "enum": ["descriptive", "outliers"]
                },
                
                "scope": {
                    "type": "string",
                    "enum": ["filtered", "all"],
                    "description": (
                        "Select filtered records or the complete dataset."
                    )
                }

            },

            "required": ["field", "analysis"]
        },

        "handler_key": "analyze_parameter"
    },

   
    {
        "name": "query_lab_records",
        "profile": "steel",
        "category": "mechanical",

        "description": (
            "Query currently filtered steel laboratory records. "
            "Supports exact text filters, multiple numeric range "
            "filters, sorting and limited record output. "
            "All numeric filters are applied together using AND logic."
        ),

        "parameters": {
            "type": "object",
            "properties": {

                "coil": {
                    "type": "string",
                    "minLength": 1,
                    "maxLength": 50
                },

                "grade": {
                    "type": "string",
                    "minLength": 1,
                    "maxLength": 50
                },

                "hr_grade": {
                    "type": "string",
                    "minLength": 1,
                    "maxLength": 50
                },

                "hr_mark": {
                    "type": "string",
                    "minLength": 1,
                    "maxLength": 50
                },

                "qgrade": {
                    "type": "string",
                    "minLength": 1,
                    "maxLength": 50
                },

                "field": {
                    "type": "string",
                    "enum": [
                        "ys",
                        "uts",
                        "el",
                        "thickness",
                        "hr_thickness",
                        "reduction"
                    ]
                },

                "min_value": {
                    "type": "number"
                },

                "max_value": {
                    "type": "number"
                },

                "numeric_filters": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {

                            "field": {
                                "type": "string",
                                "enum": [
                                    "ys",
                                    "uts",
                                    "el",
                                    "thickness",
                                    "hr_thickness",
                                    "reduction"
                                ]
                            },

                            "min": {
                                "type": "number"
                            },

                            "max": {
                                "type": "number"
                            }
                        },
                        "required": ["field"],
                        "additionalProperties": False
                    }
                },

                "sort_by": {
                    "type": "string",
                    "enum": [
                        "coil",
                        "date",
                        "ys",
                        "uts",
                        "el",
                        "thickness",
                        "hr_thickness",
                        "reduction"
                    ]
                },

                "sort_order": {
                    "type": "string",
                    "enum": ["asc", "desc"]
                },

                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 50
                }

            },

            "required": [],
            "additionalProperties": False
        },

        "handler_key": "query_lab_records"
    },

    # =====================================================
    # COLOR / APPEARANCE
    # =====================================================

    {
        "name": "get_color_summary",
        "profile": "color",
        "category": "appearance",

        "description": (
            "Get descriptive statistics of Delta E, Gloss "
            "and Top Thickness from the currently filtered "
            "color profile records."
        ),

        "parameters": {
            "type": "object",
            "properties": {},
            "required": []
        },

        "handler_key": "get_color_summary"
    }

]


# =========================================================
# CATALOG ACCESS
# =========================================================

def get_tool_catalog(profile=None, category=None):

    if profile is not None:

        if not isinstance(profile, str) or not profile.strip():
            raise ValueError("Invalid profile.")

        profile = profile.strip().lower()

    if category is not None:

        if not isinstance(category, str) or not category.strip():
            raise ValueError("Invalid category.")

        category = category.strip().lower()

    result = []

    for tool in TOOL_CATALOG:

        if profile is not None:
            if tool.get("profile") != profile:
                continue

        if category is not None:
            if tool.get("category") != category:
                continue

        result.append(tool)

    return deepcopy(result)


def get_profiles():

    profiles = []

    for tool in TOOL_CATALOG:

        profile = tool.get("profile")

        if profile and profile not in profiles:
            profiles.append(profile)

    return profiles


def get_categories(profile=None):

    tools = get_tool_catalog(profile=profile)

    categories = []

    for tool in tools:

        category = tool.get("category")

        if category and category not in categories:
            categories.append(category)

    return categories


# =========================================================
# BACKWARD COMPATIBILITY
# =========================================================

def get_steel_tool_catalog():

    return get_tool_catalog(profile="steel")
