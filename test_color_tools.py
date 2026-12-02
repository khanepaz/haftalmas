
# -*- coding: utf-8 -*-

from modules.ai_core.color_tools import register_color_tools
from modules.ai_core.tool_registry import ToolRegistry


# Fake color records
records = [
    {
        "delta_e": 0.8,
        "gloss": 65,
        "top_thickness": 18
    },
    {
        "delta_e": 1.2,
        "gloss": 70,
        "top_thickness": 20
    },
    {
        "delta_e": 1.0,
        "gloss": 75,
        "top_thickness": 22
    }
]


def records_provider():
    return records


# Create registry
registry = ToolRegistry()

# Register color tools
register_color_tools(registry, records_provider)

# Get tool handler
tool = registry.get_tool("get_color_summary")

# Execute tool
result = tool["handler"]()

print("SUCCESS:", result["success"])
print("RECORD COUNT:", result["record_count"])
print("PROPERTIES:")

for field, stats in result["properties"].items():
    print("\n", field)
    print("Mean:", stats["mean"])
    print("Min:", stats["min"])
    print("Max:", stats["max"])
