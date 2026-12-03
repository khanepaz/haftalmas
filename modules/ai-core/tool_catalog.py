
# -*- coding: utf-8 -*-

"""
HAFT ALMAS AI - Tool Catalog

Central definitions for Steel profile tools.

Responsibilities:
- Store tool names and descriptions.
- Define input parameter schemas.
- Identify the corresponding handler.
- Provide independent copies of tool definitions.

Python 3.5 compatible.
"""

from copy import deepcopy


# ---------------------------------------------------------
# Steel Tool Definitions
# ---------------------------------------------------------

STEEL_TOOL_CATALOG = [

    {
        "name": "get_mechanical_summary",

        "description": (
            "Get descriptive statistics of YS, UTS and EL "
            "from the currently filtered steel records. "
            "The result includes total record count, valid "
            "count and missing count for each property."
        ),

        "parameters": {
            "type": "object",
            "properties": {},
            "required": []
        },

        "handler_key": "get_mechanical_summary"
    },

    {
        "name": "analyze_parameter",

        "description": (
            "Analyze one mechanical parameter from the currently "
            "filtered steel records. Supported parameters: ys, uts, el. "
            "Supported analyses: descriptive, outliers. "
            "Use descriptive for statistical summary and outliers "
            "for IQR statistical outlier detection."
        ),

        "parameters": {
            "type": "object",
            "properties": {

                "field": {
                    "type": "string",
                    "enum": [
                        "ys",
                        "uts",
                        "el"
                    ]
                },

                "analysis": {
                    "type": "string",
                    "enum": [
                        "descriptive",
                        "outliers"
                    ]
                }

            },

            "required": [
                "field",
                "analysis"
            ]
        },

        "handler_key": "analyze_parameter"
    }

]


# ---------------------------------------------------------
# Catalog Access
# ---------------------------------------------------------

def get_steel_tool_catalog():

    """
    Return independent copies of Steel tool definitions.

    Changes made to the returned data will not modify
    the original catalog.
    """

    return deepcopy(STEEL_TOOL_CATALOG)
