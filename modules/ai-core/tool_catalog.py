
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


    {
        "name": "analyze_by_group",
        "profile": "steel",
        "category": "mechanical",

        "description": (
            "Analyze steel laboratory records by a categorical "
            "field. Supported group fields: grade, hr_grade, "
            "hr_mark and qgrade. Calculate descriptive statistics "
            "for selected numeric metrics in each group. "
            "Optionally calculate total weight in tonnes. "
            "Use scope='filtered' for currently filtered records "
            "or scope='all' for the complete loaded dataset. "
            "Default metrics are ys, uts and el. "
            "Default scope is filtered."
        ),

        "parameters": {
            "type": "object",
            "properties": {

                "group_field": {
                    "type": "string",
                    "enum": [
                        "grade",
                        "hr_grade",
                        "hr_mark",
                        "qgrade"
                    ],
                    "description": (
                        "Categorical field used to create groups."
                    )
                },

                "metrics": {
                    "type": "array",
                    "items": {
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
                    "description": (
                        "Numeric fields to analyze. "
                        "Defaults to ys, uts and el."
                    )
                },

                "scope": {
                    "type": "string",
                    "enum": [
                        "filtered",
                        "all"
                    ],
                    "description": (
                        "Use filtered for current filtered records "
                        "or all for the complete loaded dataset."
                    )
                },

                "include_weight": {
                    "type": "boolean",
                    "description": (
                        "If true, calculate total weight in tonnes "
                        "for each group. Default is false."
                    )
                }

            },

            "required": ["group_field"],
            "additionalProperties": False
        },

        "handler_key": "analyze_by_group"
    },


    {
        "name": "analyze_correlation",
        "profile": "steel",
        "category": "mechanical",

        "description": (
            "Calculate Pearson correlation between two numeric "
            "steel laboratory parameters. Supported fields: ys, "
            "uts, el, thickness, hr_thickness and reduction. "
            "Only valid paired numeric records are included. "
            "Use scope='filtered' for currently filtered records "
            "or scope='all' for the complete loaded dataset. "
            "Correlation measures linear association, not causation."
        ),

        "parameters": {
            "type": "object",
            "properties": {

                "field_x": {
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

                "field_y": {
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

                "scope": {
                    "type": "string",
                    "enum": [
                        "filtered",
                        "all"
                    ],
                    "description": (
                        "Select filtered records or the complete dataset."
                    )
                }

            },

            "required": [
                "field_x",
                "field_y"
            ],

            "additionalProperties": False
        },

        "handler_key": "analyze_correlation"
    },

    {
        "name": "analyze_correlation_matrix",
        "profile": "steel",
        "category": "mechanical",

        "description": (
            "Calculate a Pearson correlation matrix for selected "
            "numeric steel laboratory parameters. Supported fields: "
            "ys, uts, el, thickness, hr_thickness and reduction. "
            "If fields are omitted, all six fields are analyzed. "
            "Each matrix cell includes its valid paired record count. "
            "Use scope='filtered' or scope='all'."
        ),

        "parameters": {
            "type": "object",
            "properties": {

                "fields": {
                    "type": "array",
                    "items": {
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
                    "minItems": 2,
                    "uniqueItems": True
                },

                "scope": {
                    "type": "string",
                    "enum": [
                        "filtered",
                        "all"
                    ]
                }

            },

            "required": [],
            "additionalProperties": False
        },

        "handler_key": "analyze_correlation_matrix"
    },

    {
        "name": "analyze_steel_trend",
        "profile": "steel",
        "category": "mechanical",

        "description": (
            "Analyze steel mechanical and dimensional "
            "parameters over day, week or month periods. "
            "Supports grouping by grade, HR grade, HR mark "
            "or quality grade. Returns time series for "
            "YS, UTS, EL, thickness, HR thickness and reduction."
        ),

        "parameters": {
            "type": "object",
            "properties": {

                "metric": {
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

                "period": {
                    "type": "string",
                    "enum": ["day", "week", "month"]
                },

                "group_field": {
                    "type": "string",
                    "enum": [
                        "none",
                        "grade",
                        "hr_grade",
                        "hr_mark",
                        "qgrade"
                    ]
                },

                "measure": {
                    "type": "string",
                    "enum": ["tons", "coils"]
                },

                "top_n": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 12
                },

                "scope": {
                    "type": "string",
                    "enum": ["filtered", "all"]
                }
            },

            "required": ["metric"],
            "additionalProperties": False
        },

        "handler_key": "analyze_steel_trend"
    },

 
    {
        "name": "analyze_steel_quality",
        "profile": "steel",
        "category": "quality",

        "description": (
            "Analyze overall steel quality performance, including "
            "downgrade and defect percentages by both coil count "
            "and tonnage. Optionally group results by grade, "
            "HR grade, HR mark or quality grade. "
            "Use scope='filtered' for currently filtered records "
            "or scope='all' for the complete loaded dataset."
        ),

        "parameters": {
            "type": "object",
            "properties": {

                "group_field": {
                    "type": "string",
                    "enum": [
                        "grade",
                        "hr_grade",
                        "hr_mark",
                        "qgrade"
                    ],
                    "description": (
                        "Optional grouping field. "
                        "Omit it for an overall quality summary."
                    )
                },

                "scope": {
                    "type": "string",
                    "enum": [
                        "filtered",
                        "all"
                    ],
                    "description": (
                        "Use filtered for current filtered records "
                        "or all for the complete dataset."
                    )
                }
            },

            "required": [],
            "additionalProperties": False
        },

        "handler_key": "analyze_steel_quality"
    },
   


    {
        "name": "analyze_steel_pareto",
        "profile": "steel",
        "category": "quality",

        "description": (
            "Analyze steel downgrade and defect causes "
            "using Pareto analysis. Supports main cause, "
            "second cause or both causes. Results can be "
            "measured by tons or coils and can cover "
            "downgraded coils or all coils with defects."
        ),

        "parameters": {
            "type": "object",
            "properties": {

                "source": {
                    "type": "string",
                    "enum": [
                        "cause1",
                        "cause2",
                        "both"
                    ]
                },

                "measure": {
                    "type": "string",
                    "enum": [
                        "tons",
                        "coils"
                    ]
                },

                "cause_scope": {
                    "type": "string",
                    "enum": [
                        "downgraded",
                        "defects"
                    ]
                },

                "scope": {
                    "type": "string",
                    "enum": [
                        "filtered",
                        "all"
                    ]
                }
            },

            "required": [
                "source",
                "measure",
                "cause_scope"
            ],

            "additionalProperties": False
        },

        "handler_key": "analyze_steel_pareto"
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
            "properties": {
                "scope": {
                    "type": "string",
                    "enum": ["filtered", "all"]
                }
            },
            "required": [],
            "additionalProperties": False
        },

        "handler_key": "get_color_summary"
    },

    {
        "name": "analyze_color_parameter",
        "profile": "color",
        "category": "appearance",

        "description": (
            "Analyze a numeric color quality parameter. "
            "Supported fields: delta_e, gloss, top_thickness, "
            "thickness, bend, bend_adhesive, mek and weight_t. "
            "Supported analyses: descriptive and outliers. "
            "Outliers are detected using the IQR method."
        ),

        "parameters": {
            "type": "object",
            "properties": {

                "field": {
                    "type": "string",
                    "enum": [
                        "delta_e",
                        "gloss",
                        "top_thickness",
                        "thickness",
                        "bend",
                        "bend_adhesive",
                        "mek",
                        "weight_t"
                    ]
                },

                "analysis": {
                    "type": "string",
                    "enum": [
                        "descriptive",
                        "outliers"
                    ]
                },

                "scope": {
                    "type": "string",
                    "enum": [
                        "filtered",
                        "all"
                    ]
                }

            },

            "required": ["field"],
            "additionalProperties": False
        },

        "handler_key": "analyze_color_parameter"
    },

    {
        "name": "analyze_color_by_group",
        "profile": "color",
        "category": "appearance",

        "description": (
            "Analyze color production and quality metrics "
            "grouped by RAL, supplier, grade, thickness band "
            "or defect cause. Supported metrics include tons, "
            "coils, downgrade, defect and numeric color parameters."
        ),

        "parameters": {
            "type": "object",
            "properties": {

                "group_field": {
                    "type": "string",
                    "enum": [
                        "ral",
                        "supplier",
                        "grade",
                        "thk_band",
                        "cause1",
                        "cause2"
                    ]
                },

                "metric": {
                    "type": "string",
                    "enum": [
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
                    ]
                },

                "measure": {
                    "type": "string",
                    "enum": ["tons", "coils"]
                },

                "scope": {
                    "type": "string",
                    "enum": ["filtered", "all"]
                }

            },

            "required": ["group_field"],
            "additionalProperties": False
        },

        "handler_key": "analyze_color_by_group"
    },

    {
        "name": "analyze_color_pareto",
        "profile": "color",
        "category": "quality",

        "description": (
            "Analyze color downgrade or defect causes using "
            "Pareto analysis. Supports main cause, second cause "
            "or both causes. Results include value, percentage "
            "and cumulative percentage."
        ),

        "parameters": {
            "type": "object",
            "properties": {

                "source": {
                    "type": "string",
                    "enum": [
                        "cause1",
                        "cause2",
                        "both"
                    ]
                },

                "measure": {
                    "type": "string",
                    "enum": [
                        "tons",
                        "coils"
                    ]
                },

                "cause_scope": {
                    "type": "string",
                    "enum": [
                        "downgraded",
                        "defects"
                    ]
                },

                "scope": {
                    "type": "string",
                    "enum": [
                        "filtered",
                        "all"
                    ]
                }

            },

            "required": [],
            "additionalProperties": False
        },

        "handler_key": "analyze_color_pareto"
    },


    {
        "name": "analyze_color_trend",
        "profile": "color",
        "category": "appearance",

        "description": (
            "Analyze color production and quality metrics over "
            "day, week or month periods. Supports optional "
            "grouping by RAL, supplier, grade or other color "
            "group fields. Returns period labels and time series."
        ),

        "parameters": {
            "type": "object",
            "properties": {

                "metric": {
                    "type": "string",
                    "enum": [
                        "tons", "coils", "downgrade", "defect",
                        "delta_e", "gloss", "top_thickness",
                        "thickness", "bend", "bend_adhesive",
                        "mek", "weight_t"
                    ]
                },

                "period": {
                    "type": "string",
                    "enum": ["day", "week", "month"]
                },

                "group_field": {
                    "type": "string",
                    "enum": [
                        "none", "ral", "supplier", "grade",
                        "thk_band", "cause1", "cause2"
                    ]
                },

                "measure": {
                    "type": "string",
                    "enum": ["tons", "coils"]
                },

                "top_n": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 12
                },

                "scope": {
                    "type": "string",
                    "enum": ["filtered", "all"]
                }
            },

            "required": [],
            "additionalProperties": False
        },

        "handler_key": "analyze_color_trend"
    },

    {
        "name": "analyze_color_matrix",
        "profile": "color",
        "category": "appearance",

        "description": (
            "Create a matrix of color production or quality "
            "metrics across two grouping dimensions, such as "
            "supplier versus grade or RAL versus thickness band."
        ),

        "parameters": {
            "type": "object",
            "properties": {

                "row_field": {
                    "type": "string",
                    "enum": [
                        "ral", "supplier", "grade",
                        "thk_band", "cause1", "cause2"
                    ]
                },

                "column_field": {
                    "type": "string",
                    "enum": [
                        "ral", "supplier", "grade",
                        "thk_band", "cause1", "cause2"
                    ]
                },

                "metric": {
                    "type": "string",
                    "enum": [
                        "tons", "coils", "downgrade", "defect",
                        "delta_e", "gloss", "top_thickness",
                        "thickness", "bend", "bend_adhesive",
                        "mek", "weight_t"
                    ]
                },

                "measure": {
                    "type": "string",
                    "enum": ["tons", "coils"]
                },

                "max_rows": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 20
                },

                "max_cols": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 12
                },

                "scope": {
                    "type": "string",
                    "enum": ["filtered", "all"]
                }
            },

            "required": ["row_field", "column_field"],
            "additionalProperties": False
        },

        "handler_key": "analyze_color_matrix"
    },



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
