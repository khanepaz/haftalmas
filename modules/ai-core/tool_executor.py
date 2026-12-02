
# -*- coding: utf-8 -*-

"""
Tool Executor
-------------
Executes registered tools with permission and argument validation.
Python 3.5 compatible.
"""

from .tool_validator import ToolValidator, ToolValidationError
from .tool_permissions import (
    ToolPermissionManager,
    ToolPermissionError
)


class ToolExecutor(object):

    def __init__(self, registry, permissions):
        self.registry = registry
        self.permissions = permissions
        self.validator = ToolValidator()

    def execute(self, tool_name, arguments=None, channel="desktop"):

        if arguments is None:
            arguments = {}

        if not isinstance(arguments, dict):
            return {
                "success": False,
                "tool": tool_name,
                "result": None,
                "error": "Arguments must be a dictionary."
            }

        # 1. Find the tool

        try:
            tool = self.registry.get_tool(tool_name)

        except Exception as exc:
            return {
                "success": False,
                "tool": tool_name,
                "result": None,
                "error": str(exc)
            }

        if tool is None:
            return {
                "success": False,
                "tool": tool_name,
                "result": None,
                "error": "Tool not found."
            }

        # 2. Permission check

        try:
            if self.permissions is None:
                raise ToolPermissionError(
                    "Permission manager is not configured."
                )

            self.permissions.check_permission(
                tool_name,
                channel
            )

        except Exception as exc:
            return {
                "success": False,
                "tool": tool_name,
                "result": None,
                "error": str(exc)
            }

        # 3. Validate arguments

        try:
            parameters = tool.get("parameters", {})

            if not isinstance(parameters, dict):
                raise ToolValidationError(
                    "Tool schema must be a dictionary."
                )

            if not parameters:
                parameters = {
                    "type": "object",
                    "properties": {},
                    "required": [],
                    "additionalProperties": False
                }

            self.validator.validate(
                arguments,
                parameters
            )

        except Exception as exc:
            return {
                "success": False,
                "tool": tool_name,
                "result": None,
                "error": str(exc)
            }

        # 4. Execute handler

        handler = tool.get("handler")

        if not callable(handler):
            return {
                "success": False,
                "tool": tool_name,
                "result": None,
                "error": "Tool handler is not callable."
            }

        try:
            result = handler(**arguments)

            # Respect the handler's business-level status.

            if (
                isinstance(result, dict)
                and "success" in result
            ):
                operation_success = bool(
                    result.get("success")
                )
            else:
                operation_success = True

            error_message = None

            if not operation_success:
                error_message = result.get("error")

            return {
                "success": operation_success,
                "tool": tool_name,
                "result": result,
                "error": error_message
            }

        except Exception as exc:
            return {
                "success": False,
                "tool": tool_name,
                "result": None,
                "error": str(exc)
            }
