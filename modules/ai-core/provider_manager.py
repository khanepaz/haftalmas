# -*- coding: utf-8 -*-

"""
HAFT ALMAS AI - Provider Manager

Manages AI provider definitions.

No API calls.
No API key storage.
No network connection.
"""

from copy import deepcopy

from modules.ai_core.config_manager import (
    load_config,
    save_config
)


# --------------------------------------------------
# CONSTANTS
# --------------------------------------------------

SUPPORTED_PROTOCOLS = [
    "openai_compatible"
]


# --------------------------------------------------
# VALIDATION
# --------------------------------------------------

def _validate_provider_id(provider_id):

    if not isinstance(provider_id, str):
        raise ValueError("Provider ID must be a string.")

    provider_id = provider_id.strip().lower()

    if not provider_id:
        raise ValueError("Provider ID cannot be empty.")

    allowed = (
        "abcdefghijklmnopqrstuvwxyz"
        "0123456789_-"
    )

    for char in provider_id:

        if char not in allowed:
            raise ValueError(
                "Provider ID contains invalid characters."
            )

    return provider_id


def _validate_provider(provider):

    if not isinstance(provider, dict):
        raise ValueError(
            "Provider must be a dictionary."
        )

    required_fields = [
        "name",
        "base_url",
        "protocol",
        "enabled",
        "models",
        "default_model",
        "timeout"
    ]

    for field in required_fields:

        if field not in provider:
            raise ValueError(
                "Missing provider field: {}".format(field)
            )

    name = provider["name"]

    if not isinstance(name, str) or not name.strip():
        raise ValueError(
            "Provider name cannot be empty."
        )

    base_url = provider["base_url"]

    if not isinstance(base_url, str):
        raise ValueError(
            "Base URL must be a string."
        )

    base_url = base_url.strip().rstrip("/")

    if base_url:

        if not (
            base_url.startswith("http://")
            or base_url.startswith("https://")
        ):
            raise ValueError(
                "Base URL must start with http:// or https://"
            )

    protocol = provider["protocol"]

    if protocol not in SUPPORTED_PROTOCOLS:
        raise ValueError(
            "Unsupported provider protocol."
        )

    enabled = provider["enabled"]

    if not isinstance(enabled, bool):
        raise ValueError(
            "Enabled must be True or False."
        )

    models = provider["models"]

    if not isinstance(models, list):
        raise ValueError(
            "Models must be a list."
        )

    clean_models = []

    for model in models:

        if not isinstance(model, str):
            raise ValueError(
                "Model names must be strings."
            )

        model = model.strip()

        if not model:
            continue

        if model not in clean_models:
            clean_models.append(model)

    default_model = provider["default_model"]

    if not isinstance(default_model, str):
        raise ValueError(
            "Default model must be a string."
        )

    default_model = default_model.strip()

    if default_model and default_model not in clean_models:
        raise ValueError(
            "Default model must exist in models list."
        )

    timeout = provider["timeout"]

    if isinstance(timeout, bool) or not isinstance(timeout, int):
        raise ValueError(
            "Timeout must be an integer."
        )

    if timeout < 1 or timeout > 300:
        raise ValueError(
            "Timeout must be between 1 and 300 seconds."
        )

    return {
        "name": name.strip(),
        "base_url": base_url,
        "protocol": protocol,
        "enabled": enabled,
        "models": clean_models,
        "default_model": default_model,
        "timeout": timeout
    }


# --------------------------------------------------
# INTERNAL HELPERS
# --------------------------------------------------

def _get_providers(config=None):

    if config is None:
        config = load_config()

    providers = config.get("providers", {})

    if not isinstance(providers, dict):
        raise ValueError(
            "Invalid providers configuration."
        )

    return providers


def _save_providers(providers):

    config = load_config()

    config["providers"] = providers

    return save_config(config)


# --------------------------------------------------
# ADD PROVIDER
# --------------------------------------------------

def add_provider(provider_id, provider_data):

    provider_id = _validate_provider_id(
        provider_id
    )

    providers = _get_providers()

    if provider_id in providers:
        raise ValueError(
            "Provider already exists: {}".format(
                provider_id
            )
        )

    validated = _validate_provider(
        provider_data
    )

    providers[provider_id] = validated

    _save_providers(providers)

    return deepcopy(validated)


# --------------------------------------------------
# GET PROVIDER
# --------------------------------------------------

def get_provider(provider_id):

    provider_id = _validate_provider_id(
        provider_id
    )

    providers = _get_providers()

    if provider_id not in providers:
        raise KeyError(
            "Provider not found: {}".format(
                provider_id
            )
        )

    return deepcopy(
        providers[provider_id]
    )


# --------------------------------------------------
# LIST PROVIDERS
# --------------------------------------------------

def list_providers():

    providers = _get_providers()

    result = []

    for provider_id, provider in providers.items():

        item = deepcopy(provider)

        item["id"] = provider_id

        result.append(item)

    return result


# --------------------------------------------------
# UPDATE PROVIDER
# --------------------------------------------------

def update_provider(provider_id, updates):

    provider_id = _validate_provider_id(
        provider_id
    )

    if not isinstance(updates, dict):
        raise ValueError(
            "Updates must be a dictionary."
        )

    providers = _get_providers()

    if provider_id not in providers:
        raise KeyError(
            "Provider not found."
        )

    current = deepcopy(
        providers[provider_id]
    )

    allowed_fields = [
        "name",
        "base_url",
        "protocol",
        "enabled",
        "models",
        "default_model",
        "timeout"
    ]

    for key, value in updates.items():

        if key not in allowed_fields:
            raise ValueError(
                "Unsupported field: {}".format(key)
            )

        current[key] = value

    validated = _validate_provider(
        current
    )

    providers[provider_id] = validated

    _save_providers(providers)

    return deepcopy(validated)


# --------------------------------------------------
# ENABLE / DISABLE
# --------------------------------------------------

def set_provider_enabled(provider_id, enabled):

    if not isinstance(enabled, bool):
        raise ValueError(
            "Enabled must be True or False."
        )

    return update_provider(
        provider_id,
        {
            "enabled": enabled
        }
    )


# --------------------------------------------------
# DEFAULT MODEL
# --------------------------------------------------

def set_default_model(provider_id, model):

    provider = get_provider(
        provider_id
    )

    if model not in provider["models"]:
        raise ValueError(
            "Model does not exist in provider."
        )

    return update_provider(
        provider_id,
        {
            "default_model": model
        }
    )


# --------------------------------------------------
# DELETE PROVIDER
# --------------------------------------------------

def delete_provider(provider_id):

    provider_id = _validate_provider_id(
        provider_id
    )

    config = load_config()

    providers = _get_providers(
        config
    )

    if provider_id not in providers:
        raise KeyError(
            "Provider not found."
        )

    # Prevent deletion while assigned
    # to Desktop or Bale.

    desktop_provider = config.get(
        "desktop", {}
    ).get(
        "provider_id", ""
    )

    bale_provider = config.get(
        "bale", {}
    ).get(
        "provider_id", ""
    )

    if provider_id == desktop_provider:
        raise ValueError(
            "Provider is assigned to Desktop."
        )

    if provider_id == bale_provider:
        raise ValueError(
            "Provider is assigned to Bale."
        )

    del providers[provider_id]

    config["providers"] = providers

    save_config(config)

    return True