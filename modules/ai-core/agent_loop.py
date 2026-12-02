# -*- coding: utf-8 -*-

"""
HAFT ALMAS AI - Agent Loop

Python 3.5 compatible.

Responsibilities:
- Manage the LLM conversation loop
- Expose permitted tools to the LLM
- Validate and normalize tool calls
- Execute requested tools
- Return tool results to the LLM
- Stop safely after maximum tool cycles

This module does NOT:
- Manage API keys
- Send HTTP requests directly
- Register tools
- Bypass tool permissions
"""

import json
import copy


class AgentLoopError(Exception):
    """Base Agent Loop exception."""


class AgentLoop(object):

    DEFAULT_MAX_ITERATIONS = 5
    MAX_ITERATIONS_LIMIT = 10

    def __init__(
        self,
        llm_client,
        registry,
        executor,
        permission_manager,
        channel="desktop",
        max_iterations=5
    ):

        if max_iterations < 1:
            raise ValueError(
                "max_iterations must be at least 1."
            )

        if max_iterations > self.MAX_ITERATIONS_LIMIT:
            raise ValueError(
                "max_iterations cannot exceed 10."
            )

        self.llm_client = llm_client
        self.registry = registry
        self.executor = executor
        self.permission_manager = permission_manager
        self.channel = channel
        self.max_iterations = max_iterations

    # -----------------------------------------------------
    # Tool Schema Helpers
    # -----------------------------------------------------

    def _get_tool_function_schema(self, tool):

        function_schema = tool.get("function")

        if isinstance(function_schema, dict):
            return function_schema

        return tool

    def _get_registered_tool_names(
        self,
        registered_tools
    ):

        if not isinstance(registered_tools, list):
            raise AgentLoopError(
                "Tool Registry must return a list."
            )

        registered_names = []
        seen_names = set()

        for tool in registered_tools:

            if not isinstance(tool, dict):
                continue

            function_schema = (
                self._get_tool_function_schema(tool)
            )

            name = function_schema.get("name")

            if (
                not isinstance(name, str)
                or not name.strip()
            ):
                continue

            name = name.strip()

            if name in seen_names:
                raise AgentLoopError(
                    "Duplicate tool name in Registry: '{}'."
                    .format(name)
                )

            seen_names.add(name)
            registered_names.append(name)

        return registered_names

    def _get_allowed_tools(
        self,
        registered_tools
    ):

        allowed_tools = []

        if not isinstance(registered_tools, list):
            raise AgentLoopError(
                "Tool Registry must return a list."
            )

        for tool in registered_tools:

            if not isinstance(tool, dict):
                continue

            function_schema = (
                self._get_tool_function_schema(tool)
            )

            name = function_schema.get("name")

            if (
                not isinstance(name, str)
                or not name.strip()
            ):
                continue

            name = name.strip()

            try:
                allowed = (
                    self.permission_manager.is_allowed(
                        name,
                        self.channel
                    )
                )

            except Exception:
                allowed = False

            if allowed:
                allowed_tools.append(tool)

        return allowed_tools

    def _build_llm_tools(self, allowed_tools):

        result = []

        for tool in allowed_tools:

            function_schema = (
                self._get_tool_function_schema(tool)
            )

            name = function_schema.get("name")

            description = function_schema.get(
                "description",
                ""
            )

            parameters = function_schema.get(
                "parameters",
                {}
            )

            if not name:
                continue

            result.append({
                "type": "function",
                "function": {
                    "name": name,
                    "description": description,
                    "parameters": parameters
                }
            })

        return result

    # -----------------------------------------------------
    # Tool Call Validation and Normalization
    # -----------------------------------------------------

    def _normalize_tool_calls(
        self,
        tool_calls,
        registered_names
    ):
        """
        Validate and normalize the complete Tool Call batch.

        Returns:
            (normalized_tool_calls, error)

        If valid:
            normalized_tool_calls is a list
            error is None

        If invalid:
            normalized_tool_calls is None
            error is a string

        No tool execution happens in this method.
        """

        if not isinstance(tool_calls, list):
            return (
                None,
                "Invalid tool_calls: expected a list."
            )

        if not tool_calls:
            return (
                [],
                None
            )

        normalized_calls = []
        seen_call_ids = set()

        for index, tool_call in enumerate(
            tool_calls
        ):

            if not isinstance(tool_call, dict):

                return (
                    None,
                    (
                        "Invalid tool call at index {}: "
                        "expected a dictionary."
                    ).format(index)
                )

            # Validate and normalize call_id.

            call_id = tool_call.get(
                "call_id"
            )

            if (
                not isinstance(call_id, str)
                or not call_id.strip()
            ):

                return (
                    None,
                    (
                        "Invalid tool call at index {}: "
                        "call_id is missing or invalid."
                    ).format(index)
                )

            call_id = call_id.strip()

            if call_id in seen_call_ids:

                return (
                    None,
                    (
                        "Invalid tool call: "
                        "duplicate call_id '{}'."
                    ).format(call_id)
                )

            seen_call_ids.add(call_id)

            # Validate and normalize tool name.

            tool_name = tool_call.get(
                "name"
            )

            if (
                not isinstance(tool_name, str)
                or not tool_name.strip()
            ):

                return (
                    None,
                    (
                        "Invalid tool call at index {}: "
                        "tool name is missing or invalid."
                    ).format(index)
                )

            tool_name = tool_name.strip()

            # Verify registration.

            if tool_name not in registered_names:

                return (
                    None,
                    (
                        "Unknown tool '{}': "
                        "tool is not registered."
                    ).format(tool_name)
                )

            # Validate arguments.

            arguments = tool_call.get(
                "arguments"
            )

            if not isinstance(arguments, dict):

                return (
                    None,
                    (
                        "Invalid arguments for tool '{}': "
                        "arguments must be a dictionary."
                    ).format(tool_name)
                )

            # Build a normalized copy.
            # Execution will use this copy only.

            normalized_calls.append({
                "call_id": call_id,
                "name": tool_name,
                "arguments": copy.deepcopy(
                    arguments
                )
            })

        return (
            normalized_calls,
            None
        )

    def _validate_tool_calls(
        self,
        tool_calls,
        registered_names
    ):
        """
        Compatibility wrapper.

        Returns None if valid, otherwise an error string.
        """

        normalized_calls, error = (
            self._normalize_tool_calls(
                tool_calls,
                registered_names
            )
        )

        return error

    # -----------------------------------------------------
    # Tool Call Conversion
    # -----------------------------------------------------

    def _build_assistant_tool_message(
        self,
        content,
        tool_calls
    ):

        raw_tool_calls = []

        for tool_call in tool_calls:

            raw_tool_calls.append({
                "id": tool_call["call_id"],
                "type": "function",
                "function": {
                    "name": tool_call["name"],
                    "arguments": json.dumps(
                        tool_call["arguments"],
                        ensure_ascii=False
                    )
                }
            })

        return {
            "role": "assistant",
            "content": content,
            "tool_calls": raw_tool_calls
        }

    # -----------------------------------------------------
    # Tool Execution
    # -----------------------------------------------------

    def _execute_tool_call(self, tool_call):

        tool_name = tool_call["name"]
        arguments = tool_call["arguments"]

        # Re-check permission immediately before execution.

        try:

            self.permission_manager.check_permission(
                tool_name,
                self.channel
            )

        except Exception as error:

            return {
                "success": False,
                "tool": tool_name,
                "result": None,
                "error": str(error)
            }

    # Execute only after permission confirmation.

        try:

            result = self.executor.execute(
                tool_name,
                arguments
            )

        # Temporary debug logging.

            try:

                print("\n========== AI TOOL EXECUTION ==========")
                print("TOOL NAME:", tool_name)
                print("TOOL ARGUMENTS:", arguments)
                print("TOOL RESULT:", result)
                print("=======================================\n")

            except Exception:
                pass

            return result

        except Exception as error:

            return {
                "success": False,
                "tool": tool_name,
                "result": None,
                "error": str(error)
            }    

    # -----------------------------------------------------
    # Result Serialization
    # -----------------------------------------------------

    def _serialize_tool_result(self, result):

        try:

            return json.dumps(
                result,
                ensure_ascii=False
            )

        except Exception:

            return json.dumps(
                {
                    "success": False,
                    "error": (
                        "Tool result could not be serialized."
                    )
                },
                ensure_ascii=False
            )

    # -----------------------------------------------------
    # Response Helpers
    # -----------------------------------------------------

    def _build_response(
        self,
        success,
        content,
        error,
        llm_calls,
        tool_cycles,
        total_tool_calls,
        conversation
    ):

        return {
            "success": success,
            "content": content,
            "error": error,
            "iterations": llm_calls,
            "tool_cycles": tool_cycles,
            "tool_calls_count": total_tool_calls,
            "messages": conversation
        }

    # -----------------------------------------------------
    # Main Loop
    # -----------------------------------------------------

    def run(
        self,
        provider_id,
        messages,
        model=None
    ):

        if not isinstance(messages, list):
            raise AgentLoopError(
                "Messages must be a list."
            )

        if not messages:
            raise AgentLoopError(
                "Messages cannot be empty."
            )

        # Work on a copy.

        try:

            conversation = copy.deepcopy(
                messages
            )

        except Exception as error:

            raise AgentLoopError(
                "Messages could not be copied: {}"
                .format(error)
            )

        # -------------------------------------------------
        # Registry Snapshot
        # -------------------------------------------------

        # Registry is read exactly once per run.
        # Deep copy protects this run from external mutation.

        try:

            registered_tools = (
                self.registry.get_tools_schema()
            )

            if not isinstance(
                registered_tools,
                list
            ):

                raise AgentLoopError(
                    "Tool Registry must return a list."
                )

            registered_tools = copy.deepcopy(
                registered_tools
            )

            registered_names = (
                self._get_registered_tool_names(
                    registered_tools
                )
            )

            allowed_tools = (
                self._get_allowed_tools(
                    registered_tools
                )
            )

            llm_tools = (
                self._build_llm_tools(
                    allowed_tools
                )
            )

        except Exception as error:

            return self._build_response(
                success=False,
                content=None,
                error=(
                    "Agent tool configuration error: {}"
                    .format(error)
                ),
                llm_calls=0,
                tool_cycles=0,
                total_tool_calls=0,
                conversation=conversation
            )

        llm_calls = 0
        tool_cycles = 0
        total_tool_calls = 0

        max_llm_calls = (
            self.max_iterations + 1
        )

        # -------------------------------------------------
        # Agent Loop
        # -------------------------------------------------

        while llm_calls < max_llm_calls:

            llm_calls += 1

            # Request LLM with controlled exception handling.

            try:

                response = self.llm_client.chat(
                    provider_id=provider_id,
                    messages=conversation,
                    model=model,
                    tools=(
                        llm_tools
                        if llm_tools
                        else None
                    ),
                    tool_choice=(
                        "auto"
                        if llm_tools
                        else None
                    )
                )

            except Exception as error:

                return self._build_response(
                    success=False,
                    content=None,
                    error=(
                        "LLM request failed: {}"
                        .format(error)
                    ),
                    llm_calls=llm_calls,
                    tool_cycles=tool_cycles,
                    total_tool_calls=total_tool_calls,
                    conversation=conversation
                )

            # ---------------------------------------------
            # Validate LLM Response Structure
            # ---------------------------------------------

            if not isinstance(response, dict):

                return self._build_response(
                    success=False,
                    content=None,
                    error=(
                        "Invalid LLM response: "
                        "expected a dictionary."
                    ),
                    llm_calls=llm_calls,
                    tool_cycles=tool_cycles,
                    total_tool_calls=total_tool_calls,
                    conversation=conversation
                )

            success_value = response.get(
                "success"
            )

            if not isinstance(
                success_value,
                bool
            ):

                return self._build_response(
                    success=False,
                    content=None,
                    error=(
                        "Invalid LLM response: "
                        "success must be a boolean."
                    ),
                    llm_calls=llm_calls,
                    tool_cycles=tool_cycles,
                    total_tool_calls=total_tool_calls,
                    conversation=conversation
                )

            # API/provider failure.

            if not success_value:

                response_error = response.get(
                    "error"
                )

                if not isinstance(
                    response_error,
                    str
                ):

                    response_error = (
                        "LLM request failed."
                    )

                return self._build_response(
                    success=False,
                    content=None,
                    error=response_error,
                    llm_calls=llm_calls,
                    tool_cycles=tool_cycles,
                    total_tool_calls=total_tool_calls,
                    conversation=conversation
                )

            content = response.get(
                "content"
            )

            tool_calls = response.get(
                "tool_calls"
            )

            # Content may be text or None.
            # Other types are rejected.

            if (
                content is not None
                and not isinstance(content, str)
            ):

                return self._build_response(
                    success=False,
                    content=None,
                    error=(
                        "Invalid LLM response: "
                        "content must be a string or None."
                    ),
                    llm_calls=llm_calls,
                    tool_cycles=tool_cycles,
                    total_tool_calls=total_tool_calls,
                    conversation=conversation
                )

            # None means no Tool Calls.

            if tool_calls is None:
                tool_calls = []

            # ---------------------------------------------
            # Final Text Response
            # ---------------------------------------------

            if (
                isinstance(tool_calls, list)
                and not tool_calls
            ):

                if not isinstance(content, str):

                    return self._build_response(
                        success=False,
                        content=None,
                        error=(
                            "LLM returned no final text."
                        ),
                        llm_calls=llm_calls,
                        tool_cycles=tool_cycles,
                        total_tool_calls=total_tool_calls,
                        conversation=conversation
                    )

                conversation.append({
                    "role": "assistant",
                    "content": content
                })

                return self._build_response(
                    success=True,
                    content=content,
                    error=None,
                    llm_calls=llm_calls,
                    tool_cycles=tool_cycles,
                    total_tool_calls=total_tool_calls,
                    conversation=conversation
                )

            # ---------------------------------------------
            # Validate and Normalize Tool Calls
            # ---------------------------------------------

            normalized_tool_calls, validation_error = (
                self._normalize_tool_calls(
                    tool_calls,
                    registered_names
                )
            )

            if validation_error:

                return self._build_response(
                    success=False,
                    content=None,
                    error=validation_error,
                    llm_calls=llm_calls,
                    tool_cycles=tool_cycles,
                    total_tool_calls=total_tool_calls,
                    conversation=conversation
                )

            # ---------------------------------------------
            # Maximum Tool Cycles
            # ---------------------------------------------

            if tool_cycles >= self.max_iterations:

                return self._build_response(
                    success=False,
                    content=None,
                    error=(
                        "Maximum Agent tool cycles reached."
                    ),
                    llm_calls=llm_calls,
                    tool_cycles=tool_cycles,
                    total_tool_calls=total_tool_calls,
                    conversation=conversation
                )

            # ---------------------------------------------
            # Append Assistant Tool Call Message
            # ---------------------------------------------

            assistant_message = (
                self._build_assistant_tool_message(
                    content,
                    normalized_tool_calls
                )
            )

            conversation.append(
                assistant_message
            )

            # ---------------------------------------------
            # Execute Tool Calls
            # ---------------------------------------------

            for tool_call in normalized_tool_calls:

                total_tool_calls += 1

                execution_result = (
                    self._execute_tool_call(
                        tool_call
                    )
                )

                tool_message = {
                    "role": "tool",
                    "tool_call_id": (
                        tool_call["call_id"]
                    ),
                    "content": (
                        self._serialize_tool_result(
                            execution_result
                        )
                    )
                }

                conversation.append(
                    tool_message
                )

            tool_cycles += 1

        # -------------------------------------------------
        # Defensive Exit
        # -------------------------------------------------

        return self._build_response(
            success=False,
            content=None,
            error=(
                "Maximum Agent iterations reached."
            ),
            llm_calls=llm_calls,
            tool_cycles=tool_cycles,
            total_tool_calls=total_tool_calls,
            conversation=conversation
        )
