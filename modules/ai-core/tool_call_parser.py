# -*- coding: utf-8 -*-

"""
Tool Call Parser
----------------
Normalize and validate tool calls returned by an LLM.

This module does NOT execute tools.

Compatible with Python 3.5.1
"""

import json


class ToolCallParserError(Exception):
    """Base exception for parser errors."""
    pass


class InvalidToolCallError(ToolCallParserError):
    """Invalid tool-call structure."""
    pass


class InvalidToolArgumentsError(ToolCallParserError):
    """Invalid tool-call arguments."""
    pass


def _validate_call_id(call_id):

    if not isinstance(call_id, str):
        raise InvalidToolCallError(
            "Tool call ID must be a string."
        )

    if not call_id.strip():
        raise InvalidToolCallError(
            "Tool call ID cannot be empty."
        )

    return call_id


def _validate_function_name(name):

    if not isinstance(name, str):
        raise InvalidToolCallError(
            "Function name must be a string."
        )

    if not name.strip():
        raise InvalidToolCallError(
            "Function name cannot be empty."
        )

    return name


def _parse_arguments(arguments):

    if isinstance(arguments, dict):
        return arguments

    if not isinstance(arguments, str):
        raise InvalidToolArgumentsError(
            "Arguments must be a JSON string or dictionary."
        )

    try:
        parsed = json.loads(arguments)

    except ValueError as exc:
        raise InvalidToolArgumentsError(
            "Invalid JSON arguments: {0}".format(str(exc))
        )

    if not isinstance(parsed, dict):
        raise InvalidToolArgumentsError(
            "Arguments must be a JSON object."
        )

    return parsed


def parse_tool_calls(message):

    if not isinstance(message, dict):
        raise InvalidToolCallError(
            "Assistant message must be a dictionary."
        )

    tool_calls = message.get("tool_calls")

    if tool_calls is None:
        return []

    if not isinstance(tool_calls, list):
        raise InvalidToolCallError(
            "tool_calls must be a list."
        )

    parsed_calls = []
    used_ids = set()

    for index, tool_call in enumerate(tool_calls):

        if not isinstance(tool_call, dict):
            raise InvalidToolCallError(
                "Tool call at index {0} must be a dictionary.".format(
                    index
                )
            )

        # Validate call ID
        call_id = _validate_call_id(
            tool_call.get("id")
        )

        # Prevent duplicate call IDs
        if call_id in used_ids:
            raise InvalidToolCallError(
                "Duplicate tool call ID: {0}".format(
                    call_id
                )
            )

        used_ids.add(call_id)

        # Validate tool type if provided
        call_type = tool_call.get("type")

        if (
            call_type is not None
            and call_type != "function"
        ):
            raise InvalidToolCallError(
                "Unsupported tool call type: {0}".format(
                    call_type
                )
            )

        # Validate function data
        function_data = tool_call.get("function")

        if not isinstance(function_data, dict):
            raise InvalidToolCallError(
                "Function data at index {0} is invalid.".format(
                    index
                )
            )

        function_name = _validate_function_name(
            function_data.get("name")
        )

        # Parse arguments
        arguments = _parse_arguments(
            function_data.get("arguments")
        )

        # Normalize result
        normalized_call = {
            "call_id": call_id,
            "name": function_name,
            "arguments": arguments
        }

        parsed_calls.append(normalized_call)

    return parsed_calls