# -*- coding: utf-8 -*-

"""
Tool Permission Manager
---------------------
Controls whether a tool may be executed in a given channel.
Python 3.5 compatible.
"""


class ToolPermissionError(Exception):
    """Raised when a tool execution is not permitted."""


class ToolPermissionManager(object):

    VALID_CHANNELS = ("desktop", "bale")

    def __init__(self):

        self._policies = {}

    def set_policy(
        self,
        tool_name,
        enabled=True,
        allowed_channels=None
    ):

        if not isinstance(tool_name, str) or not tool_name.strip():
            raise ValueError("Tool name is required.")

        if not isinstance(enabled, bool):
            raise ValueError("Enabled must be boolean.")

        if allowed_channels is None:
            allowed_channels = []

        if not isinstance(allowed_channels, list):
            raise ValueError(
                "Allowed channels must be a list."
            )

        for channel in allowed_channels:

            if channel not in self.VALID_CHANNELS:
                raise ValueError(
                    "Invalid channel: {}".format(channel)
                )

        self._policies[tool_name] = {
            "enabled": enabled,
            "allowed_channels": list(allowed_channels)
        }

    def get_policy(self, tool_name):

        if tool_name not in self._policies:
            raise ToolPermissionError(
                "No permission policy defined for tool: {}".format(
                    tool_name
                )
            )

        policy = self._policies[tool_name]

        return {
            "enabled": policy["enabled"],
            "allowed_channels": list(
                policy["allowed_channels"]
            )
        }

    def is_allowed(self, tool_name, channel):

        if channel not in self.VALID_CHANNELS:
            raise ToolPermissionError(
                "Invalid execution channel: {}".format(channel)
            )

        if tool_name not in self._policies:
            return False

        policy = self._policies[tool_name]

        if not policy["enabled"]:
            return False

        if channel not in policy["allowed_channels"]:
            return False

        return True

    def check_permission(self, tool_name, channel):

        if not self.is_allowed(tool_name, channel):

            raise ToolPermissionError(
                "Tool '{}' is not permitted in channel '{}'.".format(
                    tool_name,
                    channel
                )
            )

        return True

    def remove_policy(self, tool_name):

        if tool_name not in self._policies:
            raise ToolPermissionError(
                "No policy defined for tool: {}".format(
                    tool_name
                )
            )

        del self._policies[tool_name]

        return True

    def list_policies(self):

        result = {}

        for tool_name in self._policies:

            result[tool_name] = self.get_policy(
                tool_name
            )

        return result