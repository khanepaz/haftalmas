# -*- coding: utf-8 -*-

"""
HAFT ALMAS AI - LLM Client
Compatible with Python 3.5.1

Version: 0.2

Responsibilities:
- Send chat requests to OpenAI-compatible providers
- Read provider configuration from Provider Manager
- Read API keys from Secret Manager
- Validate URLs and messages
- Normalize responses
- Handle common HTTP/network errors safely
"""

import json
import socket
import ssl
import urllib.request
import urllib.error
import urllib.parse

from modules.ai_core import config_manager
from modules.ai_core import provider_manager
from modules.ai_core import secret_manager


# ---------------------------------------------------------
# Constants
# ---------------------------------------------------------

MAX_MESSAGES = 100
MAX_TOTAL_MESSAGE_CHARS = 100000
MAX_SINGLE_MESSAGE_CHARS = 50000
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
        raise InvalidInputError("Provider URL is invalid.")

    base_url = base_url.strip()

    if not base_url:
        raise InvalidInputError("Provider URL is empty.")

    if any(char.isspace() for char in base_url):
        raise InvalidInputError("Provider URL contains whitespace.")

    try:
        parsed = urllib.parse.urlparse(base_url)

    except Exception:
        raise InvalidInputError("Provider URL is invalid.")

    if parsed.scheme not in ("http", "https"):
        raise InvalidInputError("Only HTTP and HTTPS URLs are supported.")

    if not parsed.hostname:
        raise InvalidInputError("Provider URL has no hostname.")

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
# Message validation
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
        "assistant"
    )

    total_chars = 0

    for message in messages:

        if not isinstance(message, dict):
            raise InvalidInputError(
                "Invalid message structure."
            )

        role = message.get("role")
        content = message.get("content")

        if role not in allowed_roles:
            raise InvalidInputError(
                "Invalid message role."
            )

        if not isinstance(content, str):
            raise InvalidInputError(
                "Message content must be text."
            )

        if not content.strip():
            raise InvalidInputError(
                "Message content cannot be empty."
            )

        if len(content) > MAX_SINGLE_MESSAGE_CHARS:
            raise InvalidInputError(
                "Message is too large."
            )

        total_chars += len(content)

    if total_chars > MAX_TOTAL_MESSAGE_CHARS:
        raise InvalidInputError(
            "Total message size is too large."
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

def _build_payload(model, messages):

    return {
        "model": model,
        "messages": messages
    }


# ---------------------------------------------------------
# Response
# ---------------------------------------------------------

def _extract_content(response_data):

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

    if not isinstance(content, str):
        raise InvalidResponseError(
            "Provider content is invalid or unsupported."
        )

    return content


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

        response = urllib.request.urlopen(
            request,
            timeout=timeout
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

def chat(provider_id, messages, model=None):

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

        # Validate input
        _validate_messages(messages)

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
            messages
        )

        # Request
        response_data = _send_request(
            endpoint,
            api_key,
            payload,
            timeout
        )

        # Response
        content = _extract_content(
            response_data
        )

        return {
            "success": True,
            "content": content,
            "provider": provider_id,
            "model": selected_model,
            "error": None
        }

    except Exception as error:

        return {
            "success": False,
            "content": None,
            "provider": provider_id,
            "model": selected_model,
            "error": str(error)
        }