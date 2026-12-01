# -*- coding: utf-8 -*-

"""
HAFT ALMAS AI - LLM Client
Compatible with Python 3.5.1

Version: 0.3

Responsibilities:
- Send chat requests to OpenAI-compatible providers
- Support optional tool definitions
- Support tool_choice
- Parse tool calls returned by the LLM
- Read provider configuration
- Read API keys from Secret Manager
- Validate URLs, messages and tool definitions
- Handle common HTTP/network errors safely

This module does NOT execute tools.
"""

import json
import os
import socket
import ssl
import urllib.request
import urllib.error
import urllib.parse

from modules.ai_core import config_manager
from modules.ai_core import provider_manager
from modules.ai_core import secret_manager
from modules.ai_core import tool_call_parser


# ---------------------------------------------------------
# Constants
# ---------------------------------------------------------

MAX_MESSAGES = 100
MAX_TOTAL_MESSAGE_CHARS = 100000
MAX_SINGLE_MESSAGE_CHARS = 50000

MAX_TOOLS = 50
MAX_TIMEOUT = 300
DEFAULT_TIMEOUT = 30


# ---------------------------------------------------------
# Exceptions
# ---------------------------------------------------------

class LLMClientError(Exception):
    pass


class ProviderDisabledError(LLMClientError):
    pass


class MissingAPIKeyError(LLMClientError):
    pass


class InvalidModelError(LLMClientError):
    pass


class ConnectionErrorLLM(LLMClientError):
    pass


class HTTPErrorLLM(LLMClientError):
    pass


class InvalidResponseError(LLMClientError):
    pass


class InvalidInputError(LLMClientError):
    pass


# ---------------------------------------------------------
# URL / Endpoint
# ---------------------------------------------------------

def _build_endpoint(base_url):

    if not isinstance(base_url, str):
        raise InvalidInputError(
            "Provider URL is invalid."
        )

    base_url = base_url.strip()

    if not base_url:
        raise InvalidInputError(
            "Provider URL is empty."
        )

    if any(char.isspace() for char in base_url):
        raise InvalidInputError(
            "Provider URL contains whitespace."
        )

    try:
        parsed = urllib.parse.urlparse(base_url)

    except Exception:
        raise InvalidInputError(
            "Provider URL is invalid."
        )

    if parsed.scheme not in ("http", "https"):
        raise InvalidInputError(
            "Only HTTP and HTTPS URLs are supported."
        )

    if not parsed.hostname:
        raise InvalidInputError(
        "Provider URL has no hostname."
        )

    if parsed.username or parsed.password:
        raise InvalidInputError(
            "Credentials must not be included in Provider URL."
        )

    if parsed.query or parsed.fragment:
        raise InvalidInputError(
            "Provider URL must not contain query or fragment."
        )

    path = parsed.path.rstrip("/")

    if path.endswith("/chat/completions"):
        endpoint_path = path

    else:
        endpoint_path = path + "/chat/completions"

    endpoint = urllib.parse.urlunparse(
        (
            parsed.scheme,
            parsed.netloc,
            endpoint_path,
            "",
            "",
            ""
        )
    )

    return endpoint


# ---------------------------------------------------------
# Message Validation
# ---------------------------------------------------------

def _validate_messages(messages):

    if not isinstance(messages, list):
        raise InvalidInputError(
            "Messages must be a list."
        )

    if not messages:
        raise InvalidInputError(
            "Messages cannot be empty."
        )

    if len(messages) > MAX_MESSAGES:
        raise InvalidInputError(
            "Too many messages."
        )

    allowed_roles = (
        "system",
        "user",
        "assistant",
        "tool"
    )

    total_chars = 0

    for message in messages:

        if not isinstance(message, dict):
            raise InvalidInputError(
                "Invalid message structure."
            )

        role = message.get("role")

        if role not in allowed_roles:
            raise InvalidInputError(
                "Invalid message role."
            )

        content = message.get("content")

        # Tool result message
        if role == "tool":

            if not isinstance(content, str):
                raise InvalidInputError(
                    "Tool message content must be text."
                )

            if not content.strip():
                raise InvalidInputError(
                    "Tool message content cannot be empty."
                )

            tool_call_id = message.get(
                "tool_call_id"
            )

            if (
                not isinstance(tool_call_id, str)
                or not tool_call_id.strip()
            ):
                raise InvalidInputError(
                    "Tool message requires tool_call_id."
                )

        # Assistant message containing tool calls
        elif role == "assistant" and message.get("tool_calls"):

            if content is not None and not isinstance(content, str):
                raise InvalidInputError(
                    "Assistant content must be text or None."
                )

            tool_calls = message.get("tool_calls")

            if not isinstance(tool_calls, list):
                raise InvalidInputError(
                    "Tool calls must be a list."
                )

            if not tool_calls:
                raise InvalidInputError(
                    "Tool calls cannot be empty."
                )

        # Normal system/user/assistant messages
        else:

            if not isinstance(content, str):
                raise InvalidInputError(
                    "Message content must be text."
                )

            if not content.strip():
                raise InvalidInputError(
                    "Message content cannot be empty."
                )

        content_size = (
            len(content)
            if isinstance(content, str)
            else 0
        )

        total_chars += content_size

        # Include Tool Calls in message size limits
        tool_calls = message.get("tool_calls")

        if tool_calls is not None:

            try:
                tool_calls_size = len(
                    json.dumps(
                        tool_calls,
                        ensure_ascii=False
                    )
                )

            except (TypeError, ValueError):
                raise InvalidInputError(
                    "Tool calls cannot be serialized."
                )

            total_chars += tool_calls_size

        if content_size > MAX_SINGLE_MESSAGE_CHARS:
            raise InvalidInputError(
                "Message is too large."
            )

        if total_chars > MAX_TOTAL_MESSAGE_CHARS:
            raise InvalidInputError(
                "Total message size is too large."
            )

# ---------------------------------------------------------
# Tool Validation
# ---------------------------------------------------------

def _validate_tools(tools):

    if tools is None:
        return None

    if not isinstance(tools, list):
        raise InvalidInputError(
            "Tools must be a list."
        )

    if not tools:
        raise InvalidInputError(
            "Tools list cannot be empty."
        )

    if len(tools) > MAX_TOOLS:
        raise InvalidInputError(
            "Too many tools."
        )

    used_names = set()

    for index, tool in enumerate(tools):

        if not isinstance(tool, dict):
            raise InvalidInputError(
                "Tool at index {0} must be an object.".format(
                    index
                )
            )

        if tool.get("type") != "function":
            raise InvalidInputError(
                "Only function tools are supported."
            )

        function_data = tool.get("function")

        if not isinstance(function_data, dict):
            raise InvalidInputError(
                "Tool function definition is invalid."
            )

        name = function_data.get("name")

        if not isinstance(name, str) or not name.strip():
            raise InvalidInputError(
                "Tool function name is invalid."
            )

        if name in used_names:
            raise InvalidInputError(
                "Duplicate tool name: {0}".format(name)
            )

        used_names.add(name)

        parameters = function_data.get("parameters")

        if (
            parameters is not None
            and not isinstance(parameters, dict)
        ):
            raise InvalidInputError(
                "Tool parameters must be an object."
            )

    return tools


# ---------------------------------------------------------
# Tool Choice Validation
# ---------------------------------------------------------

def _validate_tool_choice(tool_choice, tools):

    if tool_choice is None:
        return None

    if tools is None:
        raise InvalidInputError(
            "tool_choice requires tools."
        )

    # Standard values
    if isinstance(tool_choice, str):

        allowed_choices = (
            "auto",
            "none",
            "required"
        )

        if tool_choice not in allowed_choices:
            raise InvalidInputError(
                "Invalid tool_choice value."
            )

        return tool_choice

    # Specific function selection
    if isinstance(tool_choice, dict):

        if tool_choice.get("type") != "function":
            raise InvalidInputError(
                "Invalid tool_choice type."
            )

        function_data = tool_choice.get("function")

        if not isinstance(function_data, dict):
            raise InvalidInputError(
                "Invalid tool_choice function."
            )

        name = function_data.get("name")

        if not isinstance(name, str) or not name.strip():
            raise InvalidInputError(
                "Invalid tool_choice function name."
            )

        available_names = []

        for tool in tools:

            function_info = tool.get("function", {})

            available_names.append(
                function_info.get("name")
            )

        if name not in available_names:
            raise InvalidInputError(
                "Selected function is not present in tools."
            )

        return tool_choice

    raise InvalidInputError(
        "Invalid tool_choice structure."
    )


# ---------------------------------------------------------
# Provider
# ---------------------------------------------------------

def _get_provider(provider_id):

    provider = provider_manager.get_provider(
        provider_id
    )

    if not provider:
        raise LLMClientError(
            "Provider not found."
        )

    if not provider.get("enabled", False):
        raise ProviderDisabledError(
            "Provider is disabled."
        )

    if provider.get("protocol") != "openai_compatible":
        raise LLMClientError(
            "Unsupported Provider protocol."
        )

    return provider


# ---------------------------------------------------------
# Model
# ---------------------------------------------------------

def _get_model(provider, requested_model):

    models = provider.get("models", [])

    if requested_model:
        model = requested_model

    else:
        model = provider.get("default_model")

    if not model:
        raise InvalidModelError(
            "No model selected."
        )

    if not isinstance(model, str):
        raise InvalidModelError(
            "Model name is invalid."
        )

    if model not in models:
        raise InvalidModelError(
            "Model is not configured for Provider."
        )

    return model


# ---------------------------------------------------------
# Timeout
# ---------------------------------------------------------

def _get_timeout(provider):

    timeout = provider.get(
        "timeout",
        DEFAULT_TIMEOUT
    )

    try:
        timeout = int(timeout)

    except (TypeError, ValueError):
        timeout = DEFAULT_TIMEOUT

    if timeout < 1:
        timeout = 1

    if timeout > MAX_TIMEOUT:
        timeout = MAX_TIMEOUT

    return timeout


# ---------------------------------------------------------
# API Key
# ---------------------------------------------------------

def _get_api_key(provider_id):

    api_key = secret_manager.get_api_key(
        provider_id
    )

    if not api_key:
        raise MissingAPIKeyError(
            "API key is not configured."
        )

    if not isinstance(api_key, str):
        raise MissingAPIKeyError(
            "API key is invalid."
        )

    return api_key


# ---------------------------------------------------------
# Request Payload
# ---------------------------------------------------------

def _build_payload(
    model,
    messages,
    tools=None,
    tool_choice=None
):

    payload = {
        "model": model,
        "messages": messages
    }

    if tools is not None:
        payload["tools"] = tools

    if tool_choice is not None:
        payload["tool_choice"] = tool_choice

    return payload


# ---------------------------------------------------------
# Response Parsing
# ---------------------------------------------------------

def _extract_response(response_data):

    if not isinstance(response_data, dict):
        raise InvalidResponseError(
            "Provider response is invalid."
        )

    choices = response_data.get("choices")

    if not isinstance(choices, list) or not choices:
        raise InvalidResponseError(
            "Provider returned no choices."
        )

    first_choice = choices[0]

    if not isinstance(first_choice, dict):
        raise InvalidResponseError(
            "Provider choice is invalid."
        )

    message = first_choice.get("message")

    if not isinstance(message, dict):
        raise InvalidResponseError(
            "Provider message is invalid."
        )

    content = message.get("content")

    raw_tool_calls = message.get("tool_calls")

    # Parse Tool Calls
    try:

        parsed_tool_calls = (
            tool_call_parser.parse_tool_calls(message)
        )

    except tool_call_parser.ToolCallParserError as error:

        raise InvalidResponseError(
            "Tool call parsing failed: {0}".format(
                str(error)
            )
        )

    # Content must be text or None
    if content is not None and not isinstance(content, str):
        raise InvalidResponseError(
            "Provider content must be text or None."
        )

    # Reject response without content and without tool calls
    if content is None and not parsed_tool_calls:
        raise InvalidResponseError(
            "Provider response contains neither content nor tool calls."
        )

    if (
        isinstance(content, str)
        and not content.strip()
        and not parsed_tool_calls
    ):
        raise InvalidResponseError(
            "Provider returned empty content."
        )

    return {
        "content": content,
        "tool_calls": parsed_tool_calls
    }


# ---------------------------------------------------------
# Backward Compatibility
# ---------------------------------------------------------

def _extract_content(response_data):

    result = _extract_response(
        response_data
    )

    return result["content"]


# ---------------------------------------------------------
# HTTP Request
# ---------------------------------------------------------

def _send_request(endpoint, api_key, payload, timeout):

    try:
        body = json.dumps(
            payload,
            ensure_ascii=False
        ).encode("utf-8")

    except (TypeError, ValueError):
        raise InvalidInputError(
            "Request payload could not be encoded."
        )

    headers = {
        "Content-Type": "application/json",
        "Authorization": "Bearer " + api_key
    }

    request = urllib.request.Request(
        endpoint,
        data=body,
        headers=headers,
        method="POST"
    )

    try:

        # Locate project root
        project_root = os.path.dirname(
            os.path.dirname(
                os.path.dirname(
                    os.path.abspath(__file__)
                )
            )
        )

        # Locate CA certificate bundle
        ca_file = os.path.join(
            project_root,
            "config",
            "cacert.pem"
        )

        if not os.path.isfile(ca_file):
            raise ConnectionErrorLLM(
                "CA certificate file not found."
            )

        # Create verified SSL context
        ssl_context = ssl.create_default_context(
            cafile=ca_file
        )

        response = urllib.request.urlopen(
            request,
            timeout=timeout,
            context=ssl_context
        )

        try:
            response_body = response.read()

        finally:
            response.close()

        try:
            decoded = response_body.decode("utf-8")

            response_data = json.loads(decoded)

        except (ValueError, UnicodeDecodeError):
            raise InvalidResponseError(
                "Provider returned invalid JSON."
            )

        if not isinstance(response_data, dict):
            raise InvalidResponseError(
                "Provider response is not a JSON object."
            )

        return response_data

    except urllib.error.HTTPError as error:

        status_code = error.code

        if status_code == 400:
            message = "Provider rejected the request."

        elif status_code == 401:
            message = "Authentication failed. Check API key."

        elif status_code == 403:
            message = "Provider access denied."

        elif status_code == 404:
            message = "Provider endpoint or model not found."

        elif status_code == 429:
            message = "Provider rate limit or quota exceeded."

        elif status_code >= 500:
            message = "Provider server error."

        else:
            message = "HTTP request failed."

        raise HTTPErrorLLM(
            "{} (HTTP {})".format(
                message,
                status_code
            )
        )

    except urllib.error.URLError as error:

        reason = getattr(
            error,
            "reason",
            None
        )

        if isinstance(reason, socket.timeout):
            raise ConnectionErrorLLM(
                "Connection timeout."
            )

        if isinstance(reason, ssl.SSLError):
            raise ConnectionErrorLLM(
                "SSL connection failed."
            )

        if isinstance(reason, str):

            lower_reason = reason.lower()

            if "timed out" in lower_reason:
                raise ConnectionErrorLLM(
                    "Connection timeout."
                )

            if "ssl" in lower_reason:
                raise ConnectionErrorLLM(
                    "SSL connection failed."
                )

        raise ConnectionErrorLLM(
            "Network connection failed."
        )

    except socket.timeout:
        raise ConnectionErrorLLM(
            "Connection timeout."
        )

    except ssl.SSLError:
        raise ConnectionErrorLLM(
            "SSL connection failed."
        )

    except InvalidResponseError:
        raise

    except LLMClientError:
        raise

    except Exception:
        raise ConnectionErrorLLM(
            "Unexpected connection error."
        )

# ---------------------------------------------------------
# Main Chat Function
# ---------------------------------------------------------

def chat(
    provider_id,
    messages,
    model=None,
    tools=None,
    tool_choice=None
):

    selected_model = model

    try:

        # Global AI switch
        ai_enabled = config_manager.get_config_value(
            "enabled"
        )

        if not ai_enabled:
            raise LLMClientError(
                "AI is globally disabled."
            )

        # Validate messages
        _validate_messages(messages)

        # Validate tools
        tools = _validate_tools(
            tools
        )

        # Validate tool choice
        tool_choice = _validate_tool_choice(
            tool_choice,
            tools
        )

        # Provider
        provider = _get_provider(
            provider_id
        )

        # Model
        selected_model = _get_model(
            provider,
            model
        )

        # API key
        api_key = _get_api_key(
            provider_id
        )

        # Endpoint
        endpoint = _build_endpoint(
            provider.get("base_url", "")
        )

        # Timeout
        timeout = _get_timeout(
            provider
        )

        # Payload
        payload = _build_payload(
            selected_model,
            messages,
            tools,
            tool_choice
        )

        # Request
        response_data = _send_request(
            endpoint,
            api_key,
            payload,
            timeout
        )

        # Response parsing
        parsed_response = _extract_response(
            response_data
        )

        return {
            "success": True,
            "content": parsed_response["content"],
            "tool_calls": parsed_response["tool_calls"],
            "provider": provider_id,
            "model": selected_model,
            "error": None
        }

    except Exception as error:

        return {
            "success": False,
            "content": None,
            "tool_calls": None,
            "provider": provider_id,
            "model": selected_model,
            "error": str(error)
        }
