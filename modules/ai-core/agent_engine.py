# -*- coding: utf-8 -*-

"""
HAFT ALMAS AI - Agent Engine
Version 0.1

Initial responsibilities:
- Validate user request
- Load Desktop/Bale configuration
- Build conversation messages
- Call LLM Client
- Normalize result

No tools, memory, or autonomous cycles in this version.
"""

from modules.ai_core import config_manager
from modules.ai_core import llm_client


# ---------------------------------------------------------
# Constants
# ---------------------------------------------------------

DEFAULT_SYSTEM_PROMPT = (
    "You are HAFT ALMAS AI Assistant. "
    "Answer clearly, accurately, and professionally. "
    "Do not invent facts. If information is insufficient, "
    "state that clearly."
)

MAX_HISTORY_MESSAGES = 20
MAX_USER_MESSAGE_LENGTH = 50000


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
        raise ValueError("Channel configuration is invalid.")

    if channel == "bale" and not channel_config.get("enabled", False):
        raise ValueError("Bale AI is disabled.")

    provider_id = channel_config.get("provider_id")
    model = channel_config.get("model")

    if not provider_id:
        raise ValueError("No Provider configured for channel.")

    return provider_id, model


# ---------------------------------------------------------
# Message Validation
# ---------------------------------------------------------

def _validate_user_message(user_message):

    if not isinstance(user_message, str):
        raise ValueError("User message must be text.")

    if not user_message.strip():
        raise ValueError("User message cannot be empty.")

    if len(user_message) > MAX_USER_MESSAGE_LENGTH:
        raise ValueError("User message is too large.")


def _validate_history(history):

    if history is None:
        return []

    if not isinstance(history, list):
        raise ValueError("History must be a list.")

    history = history[-MAX_HISTORY_MESSAGES:]

    allowed_roles = (
        "user",
        "assistant"
    )

    validated = []

    for item in history:

        if not isinstance(item, dict):
            raise ValueError("Invalid history item.")

        role = item.get("role")
        content = item.get("content")

        if role not in allowed_roles:
            raise ValueError("Invalid history role.")

        if not isinstance(content, str):
            raise ValueError("History content must be text.")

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

def _build_messages(user_message, history=None, system_prompt=None):

    if system_prompt is None:
        system_prompt = DEFAULT_SYSTEM_PROMPT

    messages = [
        {
            "role": "system",
            "content": system_prompt
        }
    ]

    validated_history = _validate_history(history)

    messages.extend(validated_history)

    messages.append({
        "role": "user",
        "content": user_message
    })

    return messages


# ---------------------------------------------------------
# Main Agent
# ---------------------------------------------------------

def run(user_message, channel="desktop", history=None,
        system_prompt=None):

    try:

        # Validate input
        _validate_user_message(user_message)

        # Load configuration
        config = _load_config()

        # Global AI switch
        if not config.get("enabled", False):
            raise ValueError("AI is globally disabled.")

        # Get channel Provider and model
        provider_id, model = _get_channel_config(
            config,
            channel
        )

        # Build messages
        messages = _build_messages(
            user_message,
            history,
            system_prompt
        )

        # Call LLM Client
        result = llm_client.chat(
            provider_id,
            messages,
            model=model
        )

        # Normalize result
        if not result.get("success", False):

            return {
                "success": False,
                "answer": None,
                "error": result.get(
                    "error",
                    "AI request failed."
                ),
                "provider": provider_id,
                "model": model,
                "channel": channel
            }

        return {
            "success": True,
            "answer": result.get("content"),
            "error": None,
            "provider": result.get("provider"),
            "model": result.get("model"),
            "channel": channel
        }

    except Exception as error:

        return {
            "success": False,
            "answer": None,
            "error": str(error),
            "provider": None,
            "model": None,
            "channel": channel
        }