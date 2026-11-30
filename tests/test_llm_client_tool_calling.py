import os
import sys
import unittest

# پیدا کردن ریشه پروژه
PROJECT_ROOT = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..")
)

# اضافه کردن ریشه پروژه به مسیر جستجوی Python
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from modules.ai_core import llm_client


class TestLLMClientToolCalling(unittest.TestCase):

    # ----------------------------------------------
    # Test 1: Backward compatibility
    # ----------------------------------------------

    def test_normal_payload(self):

        messages = [
            {
                "role": "user",
                "content": "Hello"
            }
        ]

        payload = llm_client._build_payload(
            "model-test",
            messages
        )

        self.assertEqual(
            payload,
            {
                "model": "model-test",
                "messages": messages
            }
        )

    # ----------------------------------------------
    # Test 2: Payload with tools
    # ----------------------------------------------

    def test_payload_with_tools(self):

        messages = [
            {
                "role": "user",
                "content": "Find coil ST37"
            }
        ]

        tools = [
            {
                "type": "function",
                "function": {
                    "name": "search_coils",
                    "description": "Search coils",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "grade": {
                                "type": "string"
                            }
                        }
                    }
                }
            }
        ]

        payload = llm_client._build_payload(
            "model-test",
            messages,
            tools=tools,
            tool_choice="auto"
        )

        self.assertEqual(
            payload["tools"],
            tools
        )

        self.assertEqual(
            payload["tool_choice"],
            "auto"
        )

    # ----------------------------------------------
    # Test 3: Normal response
    # ----------------------------------------------

    def test_normal_response(self):

        response = {
            "choices": [
                {
                    "message": {
                        "role": "assistant",
                        "content": "Hello",
                        "tool_calls": None
                    }
                }
            ]
        }

        result = llm_client._extract_response(
            response
        )

        self.assertEqual(
            result["content"],
            "Hello"
        )

        self.assertEqual(
            result["tool_calls"],
            []
        )

    # ----------------------------------------------
    # Test 4: Tool call response
    # ----------------------------------------------

    def test_tool_call_response(self):

        response = {
            "choices": [
                {
                    "message": {
                        "role": "assistant",
                        "content": None,
                        "tool_calls": [
                            {
                                "id": "call_001",
                                "type": "function",
                                "function": {
                                    "name": "search_coils",
                                    "arguments": (
                                        '{"grade": "ST37"}'
                                    )
                                }
                            }
                        ]
                    }
                }
            ]
        }

        result = llm_client._extract_response(
            response
        )

        self.assertIsNone(
            result["content"]
        )

        self.assertEqual(
            len(result["tool_calls"]),
            1
        )

        self.assertEqual(
            result["tool_calls"][0]["call_id"],
            "call_001"
        )

        self.assertEqual(
            result["tool_calls"][0]["name"],
            "search_coils"
        )

        self.assertEqual(
            result["tool_calls"][0]["arguments"]["grade"],
            "ST37"
        )

    # ----------------------------------------------
    # Test 5: Invalid tool arguments
    # ----------------------------------------------

    def test_invalid_tool_arguments(self):

        response = {
            "choices": [
                {
                    "message": {
                        "role": "assistant",
                        "content": None,
                        "tool_calls": [
                            {
                                "id": "call_002",
                                "type": "function",
                                "function": {
                                    "name": "search_coils",
                                    "arguments": '{"grade":'
                                }
                            }
                        ]
                    }
                }
            ]
        }

        with self.assertRaises(
            llm_client.InvalidResponseError
        ):

            llm_client._extract_response(
                response
            )

    # ----------------------------------------------
    # Test 6: Tool choice without tools
    # ----------------------------------------------

    def test_tool_choice_without_tools(self):

        with self.assertRaises(
            llm_client.InvalidInputError
        ):

            llm_client._validate_tool_choice(
                "auto",
                None
            )

    # ----------------------------------------------
    # Test 7: Duplicate tool names
    # ----------------------------------------------

    def test_duplicate_tool_names(self):

        tools = [
            {
                "type": "function",
                "function": {
                    "name": "tool_a",
                    "parameters": {}
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "tool_a",
                    "parameters": {}
                }
            }
        ]

        with self.assertRaises(
            llm_client.InvalidInputError
        ):

            llm_client._validate_tools(
                tools
            )


if __name__ == "__main__":

    unittest.main(verbosity=2)