# -*- coding: utf-8 -*-

import os
import sys

PROJECT_ROOT = os.path.dirname(
    os.path.dirname(os.path.abspath(__file__))
)

if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from modules.ai_core import llm_client


print("TEST 1: Endpoint normalization")

assert llm_client._build_endpoint(
    "https://api.example.com/v1"
) == "https://api.example.com/v1/chat/completions"

assert llm_client._build_endpoint(
    "https://api.example.com/v1/"
) == "https://api.example.com/v1/chat/completions"

assert llm_client._build_endpoint(
    "https://api.example.com/v1/chat/completions"
) == "https://api.example.com/v1/chat/completions"

print("TEST 1 PASSED")


print("\nTEST 2: Invalid URL")

invalid_urls = [
    "",
    "ftp://example.com",
    "not-a-url",
    "https://example.com/path with space",
    "https://user:password@example.com/v1",
    "https://example.com/v1?token=123"
]

for url in invalid_urls:

    try:
        llm_client._build_endpoint(url)

        raise AssertionError(
            "Invalid URL was accepted: {}".format(url)
        )

    except llm_client.InvalidInputError:
        pass

print("TEST 2 PASSED")


print("\nTEST 3: Message validation")

valid_messages = [
    {
        "role": "user",
        "content": "Hello"
    }
]

llm_client._validate_messages(
    valid_messages
)

print("Valid message accepted")


invalid_messages = [
    [],
    "not-a-list",
    [
        {
            "role": "unknown",
            "content": "Hello"
        }
    ],
    [
        {
            "role": "user",
            "content": ""
        }
    ],
    [
        {
            "role": "user",
            "content": 123
        }
    ]
]

for messages in invalid_messages:

    try:
        llm_client._validate_messages(messages)

        raise AssertionError(
            "Invalid messages were accepted."
        )

    except llm_client.InvalidInputError:
        pass

print("TEST 3 PASSED")


print("\nTEST 4: Message size limit")

large_message = [
    {
        "role": "user",
        "content": "A" * 50001
    }
]

try:

    llm_client._validate_messages(
        large_message
    )

    raise AssertionError(
        "Oversized message was accepted."
    )

except llm_client.InvalidInputError:
    pass

print("TEST 4 PASSED")


print("\nALL VALIDATION TESTS PASSED")