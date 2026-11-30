# -*- coding: utf-8 -*-

import json
import os
import sys

# Add project root to Python path
PROJECT_ROOT = os.path.dirname(
    os.path.dirname(os.path.abspath(__file__))
)

if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from modules.ai_core import llm_client


class FakeResponse(object):

    def __init__(self, data):
        self.data = data

    def read(self):
        return self.data

    def close(self):
        pass


# Save original functions
original_provider = llm_client.provider_manager.get_provider
original_secret = llm_client.secret_manager.get_api_key
original_config = llm_client.config_manager.get_config_value
original_urlopen = llm_client.urllib.request.urlopen

http_calls = []


def fake_urlopen(request, timeout=None):

    http_calls.append(request)

    response_data = {
        "choices": [
            {
                "message": {
                    "role": "assistant",
                    "content": "Test response"
                }
            }
        ]
    }

    return FakeResponse(
        json.dumps(response_data).encode("utf-8")
    )


def setup_provider(enabled=True):

    llm_client.provider_manager.get_provider = (
        lambda provider_id: {
            "name": "Test Provider",
            "base_url": "https://example.com/v1",
            "protocol": "openai_compatible",
            "enabled": enabled,
            "models": ["test-model"],
            "default_model": "test-model",
            "timeout": 30
        }
    )


def setup_api_key(key="fake-test-key"):

    llm_client.secret_manager.get_api_key = (
        lambda provider_id: key
    )


def setup_ai_enabled(enabled=True):

    llm_client.config_manager.get_config_value = (
        lambda key, section=None: enabled
    )


messages = [
    {
        "role": "user",
        "content": "Hello"
    }
]


try:

    # Mock HTTP
    llm_client.urllib.request.urlopen = fake_urlopen

    print("\nTEST 1: AI disabled")

    setup_ai_enabled(False)
    setup_provider(True)
    setup_api_key()

    result = llm_client.chat(
        "test_provider",
        messages
    )

    print(result)

    assert result["success"] is False
    assert "disabled" in result["error"].lower()
    assert len(http_calls) == 0

    print("TEST 1 PASSED")


    print("\nTEST 2: Provider disabled")

    setup_ai_enabled(True)
    setup_provider(False)
    setup_api_key()

    result = llm_client.chat(
        "test_provider",
        messages
    )

    print(result)

    assert result["success"] is False
    assert "disabled" in result["error"].lower()
    assert len(http_calls) == 0

    print("TEST 2 PASSED")


    print("\nTEST 3: Missing API key")

    setup_ai_enabled(True)
    setup_provider(True)
    setup_api_key(None)

    result = llm_client.chat(
        "test_provider",
        messages
    )

    print(result)

    assert result["success"] is False
    assert "key" in result["error"].lower()
    assert len(http_calls) == 0

    print("TEST 3 PASSED")


    print("\nTEST 4: Invalid API response")

    setup_ai_enabled(True)
    setup_provider(True)
    setup_api_key()

    def invalid_urlopen(request, timeout=None):

        http_calls.append(request)

        return FakeResponse(
            b"INVALID JSON RESPONSE"
        )

    llm_client.urllib.request.urlopen = invalid_urlopen

    result = llm_client.chat(
        "test_provider",
        messages
    )

    print(result)

    assert result["success"] is False
    assert "json" in result["error"].lower()
    assert len(http_calls) == 1

    print("TEST 4 PASSED")


    print("\nALL ERROR TESTS PASSED")


finally:

    # Restore original functions
    llm_client.provider_manager.get_provider = original_provider
    llm_client.secret_manager.get_api_key = original_secret
    llm_client.config_manager.get_config_value = original_config
    llm_client.urllib.request.urlopen = original_urlopen