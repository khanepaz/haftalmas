# -*- coding: utf-8 -*-

import os
import sys
import unittest

PROJECT_ROOT = os.path.dirname(
    os.path.dirname(os.path.abspath(__file__))
)

if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from modules.ai_core.tool_validator import (
    ToolValidator,
    ToolValidationError
)


class ToolValidatorTest(unittest.TestCase):

    def setUp(self):

        self.validator = ToolValidator()

        self.schema = {
            "type": "object",
            "properties": {
                "parameter": {
                    "type": "string"
                },
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100
                }
            },
            "required": ["parameter"],
            "additionalProperties": False
        }

    def test_valid_arguments(self):

        result = self.validator.validate(
            {
                "parameter": "YS",
                "limit": 10
            },
            self.schema
        )

        self.assertTrue(result)

        print("VALID ARGUMENTS TEST PASSED")

    def test_missing_required_argument(self):

        with self.assertRaises(ToolValidationError):

            self.validator.validate(
                {
                    "limit": 10
                },
                self.schema
            )

        print("MISSING REQUIRED TEST PASSED")

    def test_wrong_type(self):

        with self.assertRaises(ToolValidationError):

            self.validator.validate(
                {
                    "parameter": 123
                },
                self.schema
            )

        print("WRONG TYPE TEST PASSED")

    def test_unknown_argument(self):

        with self.assertRaises(ToolValidationError):

            self.validator.validate(
                {
                    "parameter": "YS",
                    "unknown": 1
                },
                self.schema
            )

        print("UNKNOWN ARGUMENT TEST PASSED")

    def test_integer_range(self):

        with self.assertRaises(ToolValidationError):

            self.validator.validate(
                {
                    "parameter": "YS",
                    "limit": 101
                },
                self.schema
            )

        print("INTEGER RANGE TEST PASSED")

    def test_boolean_not_integer(self):

        with self.assertRaises(ToolValidationError):

            self.validator.validate(
                {
                    "parameter": "YS",
                    "limit": True
                },
                self.schema
            )

        print("BOOLEAN INTEGER TEST PASSED")

    def test_enum(self):

        enum_schema = {
            "type": "object",
            "properties": {
                "grade": {
                    "type": "string",
                    "enum": ["A", "B", "C"]
                }
            },
            "required": ["grade"],
            "additionalProperties": False
        }

        self.assertTrue(
            self.validator.validate(
                {"grade": "A"},
                enum_schema
            )
        )

        with self.assertRaises(ToolValidationError):

            self.validator.validate(
                {"grade": "X"},
                enum_schema
            )

        print("ENUM TEST PASSED")

    def test_string_length(self):

        string_schema = {
            "type": "object",
            "properties": {
                "parameter": {
                    "type": "string",
                    "minLength": 2,
                    "maxLength": 5
                }
            },
            "required": ["parameter"]
        }

        with self.assertRaises(ToolValidationError):

            self.validator.validate(
                {"parameter": "A"},
                string_schema
            )

        print("STRING LENGTH TEST PASSED")

    def test_nested_object(self):

        nested_schema = {
            "type": "object",
            "properties": {
                "filters": {
                    "type": "object",
                    "properties": {
                        "line": {
                            "type": "string"
                        }
                    },
                    "required": ["line"],
                    "additionalProperties": False
                }
            },
            "required": ["filters"],
            "additionalProperties": False
        }

        self.assertTrue(
            self.validator.validate(
                {
                    "filters": {
                        "line": "Line1"
                    }
                },
                nested_schema
            )
        )

        with self.assertRaises(ToolValidationError):

            self.validator.validate(
                {
                    "filters": {
                        "unknown": "value"
                    }
                },
                nested_schema
            )

        print("NESTED OBJECT TEST PASSED")

    def test_array_items(self):

        array_schema = {
            "type": "object",
            "properties": {
                "values": {
                    "type": "array",
                    "items": {
                        "type": "integer"
                    }
                }
            },
            "required": ["values"],
            "additionalProperties": False
        }

        self.assertTrue(
            self.validator.validate(
                {
                    "values": [1, 2, 3]
                },
                array_schema
            )
        )

        with self.assertRaises(ToolValidationError):

            self.validator.validate(
                {
                    "values": [1, "two", 3]
                },
                array_schema
            )

        print("ARRAY ITEMS TEST PASSED")


if __name__ == "__main__":
    unittest.main()