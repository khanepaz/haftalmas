# -*- coding: utf-8 -*-

"""
Tool Call Parser Tests
Compatible with Python 3.5.1
"""

import importlib.util
import os


# ==================================================
# 1. FIND PROJECT ROOT
# ==================================================

def find_project_root(start_path):

    current_path = os.path.abspath(start_path)

    while True:

        modules_path = os.path.join(
            current_path,
            "modules"
        )

        tests_path = os.path.join(
            current_path,
            "tests"
        )

        if (
            os.path.isdir(modules_path)
            and os.path.isdir(tests_path)
        ):
            return current_path

        parent_path = os.path.dirname(current_path)

        if parent_path == current_path:
            raise RuntimeError(
                "Project root could not be found."
            )

        current_path = parent_path


PROJECT_ROOT = find_project_root(
    os.path.dirname(os.path.abspath(__file__))
)


# ==================================================
# 2. FIND PARSER FILE
# ==================================================

modules_path = os.path.join(
    PROJECT_ROOT,
    "modules"
)

# Support both naming conventions
possible_paths = [
    os.path.join(
        modules_path,
        "ai_core",
        "tool_call_parser.py"
    ),
    os.path.join(
        modules_path,
        "ai-core",
        "tool_call_parser.py"
    )
]

parser_path = None

for path in possible_paths:

    if os.path.isfile(path):
        parser_path = path
        break


if parser_path is None:

    raise FileNotFoundError(
        "tool_call_parser.py was not found.\n"
        "Checked paths:\n{0}".format(
            "\n".join(possible_paths)
        )
    )


# ==================================================
# 3. LOAD PARSER
# ==================================================

spec = importlib.util.spec_from_file_location(
    "tool_call_parser",
    parser_path
)

parser_module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(parser_module)

parse_tool_calls = parser_module.parse_tool_calls


print("=" * 50)
print("PROJECT ROOT:", PROJECT_ROOT)
print("PARSER PATH:", parser_path)
print("PARSER LOADED SUCCESSFULLY")
print("=" * 50)


# ==================================================
# 4. TEST 1 - VALID TOOL CALL
# ==================================================

message = {
    "role": "assistant",
    "content": None,
    "tool_calls": [
        {
            "id": "call_001",
            "type": "function",
            "function": {
                "name": "search_coils",
                "arguments": '{"grade": "ST37", "limit": 10}'
            }
        }
    ]
}

result = parse_tool_calls(message)

assert len(result) == 1
assert result[0]["call_id"] == "call_001"
assert result[0]["name"] == "search_coils"
assert result[0]["arguments"]["grade"] == "ST37"
assert result[0]["arguments"]["limit"] == 10

print("TEST 1 PASSED: Valid tool call")


# ==================================================
# 5. TEST 2 - NO TOOL CALLS
# ==================================================

message = {
    "role": "assistant",
    "content": "Hello",
    "tool_calls": None
}

result = parse_tool_calls(message)

assert result == []

print("TEST 2 PASSED: No tool calls")


# ==================================================
# 6. TEST 3 - MULTIPLE TOOL CALLS
# ==================================================

message = {
    "role": "assistant",
    "content": None,
    "tool_calls": [
        {
            "id": "call_001",
            "type": "function",
            "function": {
                "name": "tool_a",
                "arguments": '{"x": 1}'
            }
        },
        {
            "id": "call_002",
            "type": "function",
            "function": {
                "name": "tool_b",
                "arguments": '{"y": 2}'
            }
        }
    ]
}

result = parse_tool_calls(message)

assert len(result) == 2

assert result[0]["call_id"] == "call_001"
assert result[0]["name"] == "tool_a"
assert result[0]["arguments"]["x"] == 1

assert result[1]["call_id"] == "call_002"
assert result[1]["name"] == "tool_b"
assert result[1]["arguments"]["y"] == 2

print("TEST 3 PASSED: Multiple tool calls")


# ==================================================
# 7. TEST 4 - INVALID JSON
# ==================================================

message = {
    "role": "assistant",
    "tool_calls": [
        {
            "id": "call_003",
            "type": "function",
            "function": {
                "name": "tool_a",
                "arguments": '{"x":'
            }
        }
    ]
}

try:

    parse_tool_calls(message)

    raise AssertionError(
        "Invalid JSON was not rejected."
    )

except parser_module.InvalidToolArgumentsError:

    print("TEST 4 PASSED: Invalid JSON rejected")

# ==================================================
# 8. TEST 5 - EMPTY CALL ID
# ==================================================

message = {
    "role": "assistant",
    "tool_calls": [
        {
            "id": "",
            "function": {
                "name": "tool_a",
                "arguments": "{}"
            }
        }
    ]
}

try:

    parse_tool_calls(message)

    raise AssertionError(
        "Empty call ID was not rejected."
    )

except parser_module.InvalidToolCallError:

    print("TEST 5 PASSED: Empty call ID rejected")


# ==================================================
# 9. TEST 6 - EMPTY FUNCTION NAME
# ==================================================

message = {
    "role": "assistant",
    "tool_calls": [
        {
            "id": "call_006",
            "function": {
                "name": "",
                "arguments": "{}"
            }
        }
    ]
}

try:

    parse_tool_calls(message)

    raise AssertionError(
        "Empty function name was not rejected."
    )

except parser_module.InvalidToolCallError:

    print("TEST 6 PASSED: Empty function name rejected")


# ==================================================
# 10. TEST 7 - ARGUMENTS MUST BE OBJECT
# ==================================================

message = {
    "role": "assistant",
    "tool_calls": [
        {
            "id": "call_007",
            "function": {
                "name": "tool_a",
                "arguments": '[1, 2, 3]'
            }
        }
    ]
}

try:

    parse_tool_calls(message)

    raise AssertionError(
        "Non-object arguments were not rejected."
    )

except parser_module.InvalidToolArgumentsError:

    print("TEST 7 PASSED: Non-object arguments rejected")


# ==================================================
# 11. TEST 8 - INVALID TOOL TYPE
# ==================================================

message = {
    "role": "assistant",
    "tool_calls": [
        {
            "id": "call_008",
            "type": "something_else",
            "function": {
                "name": "tool_a",
                "arguments": "{}"
            }
        }
    ]
}

try:

    parse_tool_calls(message)

    raise AssertionError(
        "Invalid tool type was not rejected."
    )

except parser_module.InvalidToolCallError:

    print("TEST 8 PASSED: Invalid tool type rejected")


# ==================================================
# 12. TEST 9 - DUPLICATE CALL IDs
# ==================================================

message = {
    "role": "assistant",
    "tool_calls": [
        {
            "id": "call_same",
            "function": {
                "name": "tool_a",
                "arguments": "{}"
            }
        },
        {
            "id": "call_same",
            "function": {
                "name": "tool_b",
                "arguments": "{}"
            }
        }
    ]
}

try:

    parse_tool_calls(message)

    raise AssertionError(
        "Duplicate call IDs were not rejected."
    )

except parser_module.InvalidToolCallError:

    print("TEST 9 PASSED: Duplicate IDs rejected")
# ==================================================
# 8. FINAL RESULT
# ==================================================

print("=" * 50)
print("ALL TESTS PASSED")
print("=" * 50)