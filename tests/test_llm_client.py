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


def fake_urlopen(request, timeout=None):

    body = {
        "choices": [
            {
                "message": {
                    "role": "assistant",
                    "content": "LLM Client test successful."
                }
            }
        ]
    }

    return FakeResponse(
        json.dumps(body).encode("utf-8")
    )


# Save original functions
original_provider = llm_client.provider_manager.get_provider
original_secret = llm_client.secret_manager.get_api_key
original_config = llm_client.config_manager.get_config_value
original_urlopen = llm_client.urllib.request.urlopen

try:

    # Mock global AI enabled
    llm_client.config_manager.get_config_value = (
        lambda key, section=None: True
    )

    # Mock provider
    llm_client.provider_manager.get_provider = (
        lambda provider_id: {
            "name": "Test Provider",
            "base_url": "https://example.com/v1",
            "protocol": "openai_compatible",
            "enabled": True,
            "models": ["test-model"],
            "default_model": "test-model",
            "timeout": 30
        }
    )

    # Mock API key
    llm_client.secret_manager.get_api_key = (
        lambda provider_id: "fake-test-key"
    )

    # Mock HTTP
    llm_client.urllib.request.urlopen = fake_urlopen

    messages = [
        {
            "role": "user",
            "content": "Hello"
        }
    ]

    result = llm_client.chat(
        "test_provider",
        messages
    )

    print("RESULT:", result)

    assert result["success"] is True
    assert result["content"] == "LLM Client test successful."
    assert result["provider"] == "test_provider"
    assert result["model"] == "test-model"
    assert result["error"] is None

    print("LLM CLIENT TEST PASSED")

finally:

    # Restore original functions
    llm_client.provider_manager.get_provider = original_provider
    llm_client.secret_manager.get_api_key = original_secret
    llm_client.config_manager.get_config_value = original_config
    llm_client.urllib.request.urlopen = original_urlopen