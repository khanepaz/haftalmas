# -*- coding: utf-8 -*-

import os
import sys

PROJECT_ROOT = os.path.dirname(
    os.path.dirname(os.path.abspath(__file__))
)

if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from modules.ai_core import agent_engine


# Save original functions
original_load_config = agent_engine.config_manager.load_config
original_chat = agent_engine.llm_client.chat


calls = []


def fake_chat(provider_id, messages, model=None):

    calls.append({
        "provider_id": provider_id,
        "messages": messages,
        "model": model
    })

    return {
        "success": True,
        "content": "Agent Engine test successful.",
        "provider": provider_id,
        "model": model,
        "error": None
    }


try:

    # Mock configuration
    agent_engine.config_manager.load_config = lambda: {
        "enabled": True,

        "desktop": {
            "provider_id": "test_provider",
            "model": "test-model"
        },

        "bale": {
            "enabled": False,
            "provider_id": "test_provider",
            "model": "test-model"
        },

        "agent": {
            "max_cycles": 6,
            "max_tools": 10,
            "timeout": 60
        }
    }

    # Mock LLM Client
    agent_engine.llm_client.chat = fake_chat


    print("TEST 1: Desktop request")

    result = agent_engine.run(
        "Hello Agent"
    )

    print(result)

    assert result["success"] is True
    assert result["answer"] == "Agent Engine test successful."
    assert result["provider"] == "test_provider"
    assert result["model"] == "test-model"
    assert result["channel"] == "desktop"

    print("TEST 1 PASSED")


    print("\nTEST 2: System prompt")

    sent_messages = calls[-1]["messages"]

    assert sent_messages[0]["role"] == "system"
    assert "HAFT ALMAS AI Assistant" in sent_messages[0]["content"]

    print("TEST 2 PASSED")


    print("\nTEST 3: History")

    result = agent_engine.run(
        "Second question",
        history=[
            {
                "role": "user",
                "content": "First question"
            },
            {
                "role": "assistant",
                "content": "First answer"
            }
        ]
    )

    sent_messages = calls[-1]["messages"]

    assert sent_messages[0]["role"] == "system"
    assert sent_messages[1]["content"] == "First question"
    assert sent_messages[2]["content"] == "First answer"
    assert sent_messages[3]["content"] == "Second question"

    print("TEST 3 PASSED")


    print("\nTEST 4: Bale disabled")

    result = agent_engine.run(
        "Hello",
        channel="bale"
    )

    print(result)

    assert result["success"] is False
    assert "disabled" in result["error"].lower()

    print("TEST 4 PASSED")


    print("\nTEST 5: Invalid channel")

    result = agent_engine.run(
        "Hello",
        channel="unknown"
    )

    assert result["success"] is False

    print("TEST 5 PASSED")


    print("\nTEST 6: Empty message")

    result = agent_engine.run(
        ""
    )

    assert result["success"] is False

    print("TEST 6 PASSED")


    print("\nTEST 7: LLM failure")

    def failed_chat(provider_id, messages, model=None):

        return {
            "success": False,
            "content": None,
            "provider": provider_id,
            "model": model,
            "error": "Mock connection failure"
        }

    agent_engine.llm_client.chat = failed_chat

    result = agent_engine.run(
        "Test error"
    )

    assert result["success"] is False
    assert result["error"] == "Mock connection failure"

    print("TEST 7 PASSED")


    print("\nALL AGENT ENGINE TESTS PASSED")


finally:

    # Restore original functions
    agent_engine.config_manager.load_config = original_load_config
    agent_engine.llm_client.chat = original_chat