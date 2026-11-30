# -*- coding: utf-8 -*-

"""
Tool Registry
-------------
Central registry for AI Agent tools.

This module only registers and describes tools.
Tool execution will be implemented in a later stage.
"""

import copy


class ToolRegistryError(Exception):
    """Base exception for Tool Registry."""


class DuplicateToolError(ToolRegistryError):
    """Raised when a tool name already exists."""


class ToolNotFoundError(ToolRegistryError):
    """Raised when a requested tool does not exist."""


class InvalidToolError(ToolRegistryError):
    """Raised when tool definition is invalid."""


class ToolRegistry(object):

    def __init__(self):

        self._tools = {}

    def register_tool(
        self,
        name,
        description,
        parameters,
        handler=None
    ):

        # Validate tool name
        if not isinstance(name, str) or not name.strip():
            raise InvalidToolError(
                "Tool name must be a non-empty string."
            )

        name = name.strip()

        # Validate description
        if not isinstance(description, str) or not description.strip():
            raise InvalidToolError(
                "Tool description must be a non-empty string."
            )

        # Validate parameters
        if not isinstance(parameters, dict):
            raise InvalidToolError(
                "Tool parameters must be a dictionary."
            )

        # Prevent duplicate registration
        if name in self._tools:
            raise DuplicateToolError(
                "Tool already registered: {}".format(name)
            )

        # Handler validation
        if handler is not None and not callable(handler):
            raise InvalidToolError(
                "Tool handler must be callable or None."
            )

        tool_definition = {
            "name": name,
            "description": description.strip(),
            "parameters": copy.deepcopy(parameters),
            "handler": handler
        }

        self._tools[name] = tool_definition

        return True

    def get_tool(self, name):

        if name not in self._tools:
            raise ToolNotFoundError(
                "Tool not found: {}".format(name)
            )

        tool = self._tools[name]

        # Copy the definition safely.
        # Handler must remain the original callable.
        return {
            "name": tool["name"],
            "description": tool["description"],
            "parameters": copy.deepcopy(
                tool["parameters"]
            ),
            "handler": tool["handler"]
        }

    def list_tools(self):

        return list(self._tools.keys())

    def get_tools_schema(self):

        result = []

        for name in self._tools:

            tool = self._tools[name]

            public_definition = {
                "name": tool["name"],
                "description": tool["description"],
                "parameters": copy.deepcopy(
                    tool["parameters"]
                )
            }

            result.append(public_definition)

        return result

    def unregister_tool(self, name):

        if name not in self._tools:
            raise ToolNotFoundError(
                "Tool not found: {}".format(name)
            )

        del self._tools[name]

        return True

    def clear(self):

        self._tools = {}

    def count(self):

        return len(self._tools)