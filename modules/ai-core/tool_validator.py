# -*- coding: utf-8 -*-

"""
Tool Argument Validator
---------------------
Validates tool arguments against a basic JSON Schema definition.
Python 3.5 compatible.
"""


class ToolValidationError(Exception):
    """Raised when tool arguments are invalid."""


class ToolValidator(object):

    SUPPORTED_TYPES = (
        "object",
        "string",
        "integer",
        "number",
        "boolean",
        "array"
    )

    def validate(self, arguments, schema):

        if not isinstance(schema, dict):
            raise ToolValidationError(
                "Schema must be a dictionary."
            )

        if not isinstance(arguments, dict):
            raise ToolValidationError(
                "Arguments must be a dictionary."
            )

        self._validate_object(arguments, schema)

        return True

    def _validate_object(self, arguments, schema):

        schema_type = schema.get("type")

        if schema_type != "object":
            raise ToolValidationError(
                "Root schema type must be object."
            )

        properties = schema.get("properties", {})
        required = schema.get("required", [])
        additional_properties = schema.get(
            "additionalProperties",
            True
        )

        if not isinstance(properties, dict):
            raise ToolValidationError(
                "Schema properties must be a dictionary."
            )

        if not isinstance(required, list):
            raise ToolValidationError(
                "Schema required must be a list."
            )

        # Check required fields
        for field in required:

            if field not in arguments:
                raise ToolValidationError(
                    "Missing required argument: {}".format(field)
                )

        # Check unknown fields
        if additional_properties is False:

            for field in arguments:

                if field not in properties:
                    raise ToolValidationError(
                        "Unknown argument: {}".format(field)
                    )

        # Validate each supplied field
        for field in arguments:

            if field not in properties:
                continue

            field_schema = properties[field]

            self._validate_value(
                field,
                arguments[field],
                field_schema
            )

    def _validate_value(
        self,
        field_name,
        value,
        schema
    ):

        if not isinstance(schema, dict):
            raise ToolValidationError(
                "Invalid schema for argument: {}".format(
                    field_name
                )
            )

        expected_type = schema.get("type")

        if expected_type not in self.SUPPORTED_TYPES:

            raise ToolValidationError(
                "Unsupported type for argument {}: {}".format(
                    field_name,
                    expected_type
                )
            )

        # Type validation
        if expected_type == "string":

            valid = isinstance(value, str)

        elif expected_type == "integer":

            # bool is a subclass of int in Python.
            # Therefore bool must be explicitly rejected.
            valid = (
                isinstance(value, int)
                and not isinstance(value, bool)
            )

        elif expected_type == "number":

            valid = (
                isinstance(value, (int, float))
                and not isinstance(value, bool)
            )

        elif expected_type == "boolean":

            valid = isinstance(value, bool)

        elif expected_type == "object":

            valid = isinstance(value, dict)

        elif expected_type == "array":

            valid = isinstance(value, list)

        else:

            valid = False

        if not valid:

            raise ToolValidationError(
                "Argument '{}' must be type '{}'.".format(
                    field_name,
                    expected_type
                )
            )

        # Enum validation
        if "enum" in schema:

            allowed_values = schema["enum"]

            if value not in allowed_values:

                raise ToolValidationError(
                    "Invalid value for '{}'. Allowed: {}".format(
                        field_name,
                        allowed_values
                    )
                )

        # Numeric range validation
        if expected_type in ("integer", "number"):

            if "minimum" in schema:

                if value < schema["minimum"]:

                    raise ToolValidationError(
                        "Argument '{}' is below minimum.".format(
                            field_name
                        )
                    )

            if "maximum" in schema:

                if value > schema["maximum"]:

                    raise ToolValidationError(
                        "Argument '{}' exceeds maximum.".format(
                            field_name
                        )
                    )

        # String length validation
        if expected_type == "string":

            if "minLength" in schema:

                if len(value) < schema["minLength"]:

                    raise ToolValidationError(
                        "Argument '{}' is too short.".format(
                            field_name
                        )
                    )

            if "maxLength" in schema:

                if len(value) > schema["maxLength"]:

                    raise ToolValidationError(
                        "Argument '{}' is too long.".format(
                            field_name
                        )
                    )

        # Array validation
        if expected_type == "array":

            items_schema = schema.get("items")

            if items_schema is not None:

                for index, item in enumerate(value):

                    self._validate_value(
                        "{}[{}]".format(field_name, index),
                        item,
                        items_schema
                    )

        # Nested object validation
        if expected_type == "object":

            nested_properties = schema.get(
                "properties",
                {}
            )

            nested_required = schema.get(
                "required",
                []
            )

            nested_additional = schema.get(
                "additionalProperties",
                True
            )

            for required_field in nested_required:

                if required_field not in value:

                    raise ToolValidationError(
                        "Missing required nested argument: {}".format(
                            required_field
                        )
                    )

            if nested_additional is False:

                for nested_field in value:

                    if nested_field not in nested_properties:

                        raise ToolValidationError(
                            "Unknown nested argument: {}".format(
                                nested_field
                            )
                        )

            for nested_field in value:

                if nested_field in nested_properties:

                    self._validate_value(
                        "{}.{}".format(
                            field_name,
                            nested_field
                        ),
                        value[nested_field],
                        nested_properties[nested_field]
                    )