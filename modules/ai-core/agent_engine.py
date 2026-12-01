# -*- coding: utf-8 -*-

"""
HAFT ALMAS AI - Agent Engine
Version 0.2

Responsibilities:
- Validate user request
- Load Desktop/Bale configuration
- Build conversation messages
- Support legacy direct LLM mode
- Integrate Agent Loop when tools are injected
- Normalize output and execution metrics

Python 3.5 compatible.
"""

from modules.ai_core import config_manager
from modules.ai_core import llm_client
from modules.ai_core.agent_loop import AgentLoop


# ---------------------------------------------------------
# Constants
# ---------------------------------------------------------

ENGINE_VERSION = "0.2"

DEFAULT_SYSTEM_PROMPT = (
    "You are HAFT ALMAS AI Assistant. "
    "Answer clearly, accurately, and professionally. "
    "Do not invent facts. If information is insufficient, "
    "state that clearly."
)

MAX_HISTORY_MESSAGES = 20
MAX_USER_MESSAGE_LENGTH = 50000

DEFAULT_MAX_ITERATIONS = 5
MAX_ITERATIONS_LIMIT = 10


# ---------------------------------------------------------
# Configuration
# ---------------------------------------------------------

def _load_config():

    config = config_manager.load_config()

    if not isinstance(config, dict):
        raise ValueError("AI configuration is invalid.")

    return config


def _get_channel_config(config, channel):

    if channel not in ("desktop", "bale"):
        raise ValueError("Invalid channel.")

    channel_config = config.get(channel, {})

    if not isinstance(channel_config, dict):
        raise ValueError(
            "Channel configuration is invalid."
        )

    if (
        channel == "bale"
        and not channel_config.get("enabled", False)
    ):
        raise ValueError("Bale AI is disabled.")

    provider_id = channel_config.get("provider_id")
    model = channel_config.get("model")

    if not provider_id:
        raise ValueError(
            "No Provider configured for channel."
        )

    return provider_id, model


def _get_max_iterations(config):

    agent_config = config.get("agent", {})

    if not isinstance(agent_config, dict):
        return DEFAULT_MAX_ITERATIONS

    value = agent_config.get(
        "max_cycles",
        DEFAULT_MAX_ITERATIONS
    )

    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(
            "Agent max_cycles must be an integer."
        )

    if value < 1:
        raise ValueError(
            "Agent max_cycles must be at least 1."
        )

    if value > MAX_ITERATIONS_LIMIT:
        value = MAX_ITERATIONS_LIMIT

    return value


# ---------------------------------------------------------
# Message Validation
# ---------------------------------------------------------

def _validate_user_message(user_message):

    if not isinstance(user_message, str):
        raise ValueError(
            "User message must be text."
        )

    if not user_message.strip():
        raise ValueError(
            "User message cannot be empty."
        )

    if len(user_message) > MAX_USER_MESSAGE_LENGTH:
        raise ValueError(
            "User message is too large."
        )


def _validate_history(history):

    if history is None:
        return []

    if not isinstance(history, list):
        raise ValueError(
            "History must be a list."
        )

    history = history[-MAX_HISTORY_MESSAGES:]

    allowed_roles = (
        "user",
        "assistant"
    )

    validated = []

    for item in history:

        if not isinstance(item, dict):
            raise ValueError(
                "Invalid history item."
            )

        role = item.get("role")
        content = item.get("content")

        if role not in allowed_roles:
            raise ValueError(
                "Invalid history role."
            )

        if not isinstance(content, str):
            raise ValueError(
                "History content must be text."
            )

        if not content.strip():
            continue

        validated.append({
            "role": role,
            "content": content
        })

    return validated


# ---------------------------------------------------------
# Message Builder
# ---------------------------------------------------------

def _build_messages(
    user_message,
    history=None,
    system_prompt=None
):

    if system_prompt is None:
        system_prompt = DEFAULT_SYSTEM_PROMPT

    if not isinstance(system_prompt, str):
        raise ValueError(
            "System prompt must be text."
        )

    messages = [
        {
            "role": "system",
            "content": system_prompt
        }
    ]

    validated_history = _validate_history(
        history
    )

    messages.extend(validated_history)

    messages.append({
        "role": "user",
        "content": user_message
    })

    return messages


# ---------------------------------------------------------
# Response Builder
# ---------------------------------------------------------

def _build_response(
    success,
    answer,
    error,
    provider,
    model,
    channel,
    iterations=0,
    tool_cycles=0,
    tool_calls_count=0,
    messages=None
):

    return {
        "success": success,
        "answer": answer,
        "error": error,
        "provider": provider,
        "model": model,
        "channel": channel,
        "engine_version": ENGINE_VERSION,
        "iterations": iterations,
        "tool_cycles": tool_cycles,
        "tool_calls_count": tool_calls_count,
        "messages": messages
    }


# ---------------------------------------------------------
# Tool Integration Validation
# ---------------------------------------------------------

def _validate_tool_dependencies(
    registry,
    executor,
    permission_manager
):

    supplied = [
        registry is not None,
        executor is not None,
        permission_manager is not None
    ]

    if any(supplied) and not all(supplied):

        raise ValueError(
            "Registry, Executor and Permission Manager "
            "must be provided together."
        )


# ---------------------------------------------------------
# Legacy LLM Mode
# ---------------------------------------------------------

def _run_legacy(
    provider_id,
    messages,
    model,
    channel
):

    result = llm_client.chat(
        provider_id,
        messages,
        model=model
    )

    if not isinstance(result, dict):

        return _build_response(
            success=False,
            answer=None,
            error="Invalid LLM response.",
            provider=provider_id,
            model=model,
            channel=channel,
            iterations=1,
            messages=messages
        )

    if not result.get("success", False):

        return _build_response(
            success=False,
            answer=None,
            error=result.get(
                "error",
                "AI request failed."
            ),
            provider=result.get(
                "provider",
                provider_id
            ),
            model=result.get(
                "model",
                model
            ),
            channel=channel,
            iterations=1,
            messages=messages
        )

    content = result.get("content")

    if not isinstance(content, str):

        return _build_response(
            success=False,
            answer=None,
            error="Invalid LLM content.",
            provider=result.get(
                "provider",
                provider_id
            ),
            model=result.get(
                "model",
                model
            ),
            channel=channel,
            iterations=1,
            messages=messages
        )

    final_messages = list(messages)

    final_messages.append({
        "role": "assistant",
        "content": content
    })

    return _build_response(
        success=True,
        answer=content,
        error=None,
        provider=result.get(
            "provider",
            provider_id
        ),
        model=result.get(
            "model",
            model
        ),
        channel=channel,
        iterations=1,
        messages=final_messages
    )


# ---------------------------------------------------------
# Agent Loop Mode
# ---------------------------------------------------------

def _run_with_tools(
    provider_id,
    messages,
    model,
    channel,
    registry,
    executor,
    permission_manager,
    max_iterations
):

    agent = AgentLoop(
        llm_client=llm_client,
        registry=registry,
        executor=executor,
        permission_manager=permission_manager,
        channel=channel,
        max_iterations=max_iterations
    )

    result = agent.run(
        provider_id=provider_id,
        messages=messages,
        model=model
    )

    if not isinstance(result, dict):

        return _build_response(
            success=False,
            answer=None,
            error="Invalid Agent Loop response.",
            provider=provider_id,
            model=model,
            channel=channel
        )

    return _build_response(
        success=result.get("success", False),
        answer=result.get("content"),
        error=result.get("error"),
        provider=provider_id,
        model=model,
        channel=channel,
        iterations=result.get(
            "iterations",
            0
        ),
        tool_cycles=result.get(
            "tool_cycles",
            0
        ),
        tool_calls_count=result.get(
            "tool_calls_count",
            0
        ),
        messages=result.get("messages")
    )


# ---------------------------------------------------------
# Main Agent
# ---------------------------------------------------------

def run(
    user_message,
    channel="desktop",
    history=None,
    system_prompt=None,
    registry=None,
    executor=None,
    permission_manager=None
):

    provider_id = None
    model = None

    try:

        # Validate dependencies.

        _validate_tool_dependencies(
            registry,
            executor,
            permission_manager
        )

        # Validate input.

        _validate_user_message(
            user_message
        )

        # Load configuration.

        config = _load_config()

        # Global AI switch.

        if not config.get("enabled", False):

            raise ValueError(
                "AI is globally disabled."
            )

        # Channel configuration.

        provider_id, model = (
            _get_channel_config(
                config,
                channel
            )
        )

        # Build messages.

        messages = _build_messages(
            user_message,
            history,
            system_prompt
        )

        # -------------------------------------------------
        # Legacy Mode
        # -------------------------------------------------

        if registry is None:

            return _run_legacy(
                provider_id,
                messages,
                model,
                channel
            )

        # -------------------------------------------------
        # Agent Loop Mode
        # -------------------------------------------------

        max_iterations = (
            _get_max_iterations(config)
        )

        return _run_with_tools(
            provider_id=provider_id,
            messages=messages,
            model=model,
            channel=channel,
            registry=registry,
            executor=executor,
            permission_manager=permission_manager,
            max_iterations=max_iterations
        )

    except Exception as error:

        return _build_response(
            success=False,
            answer=None,
            error=str(error),
            provider=provider_id,
            model=model,
            channel=channel
        )
