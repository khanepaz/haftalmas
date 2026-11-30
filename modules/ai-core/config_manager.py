# -*- coding: utf-8 -*-

"""
HAFT ALMAS AI - Configuration Manager

Responsible for:
- Loading AI configuration
- Providing default configuration
- Saving configuration locally

This module does NOT:
- Connect to any AI provider
- Store API keys
- Execute AI tools
"""

import os
import json
import tempfile


# --------------------------------------------------
# DEFAULT CONFIGURATION
# --------------------------------------------------

DEFAULT_CONFIG = {
    "enabled": False,

    "desktop": {
        "provider_id": "",
        "model": ""
    },
    "providers": {},

    "bale": {
        "enabled": False,
        "provider_id": "",
        "model": ""
    },

    "agent": {
        "max_cycles": 6,
        "max_tools": 10,
        "timeout": 60
    },

    "version": 1
}


# --------------------------------------------------
# PATHS
# --------------------------------------------------

def get_project_root():
    """
    Returns the HAFT ALMAS project root directory.
    """

    current_dir = os.path.dirname(os.path.abspath(__file__))

    # ai_core -> modules -> project root
    project_root = os.path.dirname(
        os.path.dirname(current_dir)
    )

    return project_root


def get_config_path():
    """
    Returns the AI configuration file path.
    """

    project_root = get_project_root()

    config_dir = os.path.join(
        project_root,
        "config"
    )

    return os.path.join(
        config_dir,
        "ai_config.json"
    )


# --------------------------------------------------
# CONFIGURATION
# --------------------------------------------------

def _copy_defaults():
    """
    Creates an independent copy of default settings.
    """

    return json.loads(
        json.dumps(DEFAULT_CONFIG)
    )


def _merge_config(defaults, loaded):
    """
    Merges loaded settings with defaults.

    Missing configuration keys are filled
    using default values.
    """

    result = _copy_defaults()

    for key, value in loaded.items():

        if key not in result:
            continue

        if isinstance(result[key], dict):

            if isinstance(value, dict):

                result[key].update(value)

        else:

            result[key] = value

    return result


def load_config():
    """
    Loads AI configuration.

    If the configuration file does not exist,
    default settings are returned.
    """

    config_path = get_config_path()

    if not os.path.exists(config_path):
        return _copy_defaults()

    with open(
        config_path,
        "r",
        encoding="utf-8"
    ) as file:

        loaded_config = json.load(file)

    if not isinstance(loaded_config, dict):
        raise ValueError(
            "AI configuration must be a JSON object."
        )

    return _merge_config(
        DEFAULT_CONFIG,
        loaded_config
    )


def save_config(config):
    """
    Saves AI configuration safely.

    A temporary file is created first.
    The existing configuration is replaced
    only after the temporary file is written.
    """

    if not isinstance(config, dict):
        raise ValueError(
            "Configuration must be a dictionary."
        )

    config_path = get_config_path()

    config_dir = os.path.dirname(config_path)

    if not os.path.exists(config_dir):
        os.makedirs(config_dir)

    # Merge with defaults
    final_config = _merge_config(
        DEFAULT_CONFIG,
        config
    )

    temp_path = None

    try:

        fd, temp_path = tempfile.mkstemp(
            prefix="ai_config_",
            suffix=".tmp",
            dir=config_dir
        )

        with os.fdopen(
            fd,
            "w",
            encoding="utf-8"
        ) as file:

            json.dump(
                final_config,
                file,
                indent=4,
                ensure_ascii=False
            )

        # Atomic replacement
        os.replace(
            temp_path,
            config_path
        )

        temp_path = None

    finally:

        if temp_path and os.path.exists(temp_path):

            try:
                os.remove(temp_path)

            except Exception:
                pass

    return final_config


def update_config(section, key, value):
    """
    Updates one configuration value.

    Example:
        update_config(
            "desktop",
            "model",
            "some-model"
        )
    """

    config = load_config()

    if section not in config:
        raise ValueError(
            "Unknown configuration section: {}".format(
                section
            )
        )

    if not isinstance(config[section], dict):
        raise ValueError(
            "Section is not configurable."
        )

    config[section][key] = value

    return save_config(config)


def get_config_value(section, key=None):
    """
    Reads a configuration value.

    Examples:
        get_config_value("enabled")

        get_config_value(
            "desktop",
            "provider_id"
        )
    """

    config = load_config()

    if key is None:

        if section not in config:
            raise KeyError(section)

        return config[section]

    if section not in config:
        raise KeyError(section)

    if key not in config[section]:
        raise KeyError(key)

    return config[section][key]
