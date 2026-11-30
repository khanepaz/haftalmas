# -*- coding: utf-8 -*-

"""
Tool Executor
-------------
Executes registered tools in a controlled manner.
"""

from modules.ai_core.tool_registry import (
    ToolNotFoundError
)


class ToolExecutionError(Exception):
    """Base execution error."""


class ToolHandlerMissingError(ToolExecutionError):
    """Tool has no executable handler."""


class ToolArgumentsError(ToolExecutionError):
    """Invalid tool arguments."""


class ToolExecutor(object):

    def __init__(self, registry):

        self.registry = registry

    def execute(self, tool_name, arguments=None):

        # 1. Normalize arguments
        if arguments is None:
            arguments = {}

        if not isinstance(arguments, dict):
            return {
                "success": False,
                "tool": tool_name,
                "result": None,
                "error": "Arguments must be a dictionary."
            }

        # 2. Find tool
        try:
            tool = self.registry.get_tool(tool_name)

        except ToolNotFoundError as error:

            return {
                "success": False,
                "tool": tool_name,
                "result": None,
                "error": str(error)
            }

        # 3. Get handler
        handler = tool.get("handler")

        if not callable(handler):

            return {
                "success": False,
                "tool": tool_name,
                "result": None,
                "error": "Tool has no executable handler."
            }

        # 4. Execute handler
        try:

            result = handler(**arguments)

            return {
                "success": True,
                "tool": tool_name,
                "result": result,
                "error": None
            }

        except Exception as error:

            return {
                "success": False,
                "tool": tool_name,
                "result": None,
                "error": "Tool execution failed: {}".format(
                    str(error)
                )
            }