# -*- coding: utf-8 -*-

"""
HAFT ALMAS AI - Secret Manager

Windows DPAPI-based secret storage.

Security:
- Uses Windows DPAPI (Current User scope)
- No hard-coded encryption key
- No plaintext API keys written to disk
- No network communication
- No external Python dependencies

Compatibility target:
- Windows 7
- Python 3.5.1
"""

import os
import json
import base64
import ctypes
import tempfile

from ctypes import wintypes


# --------------------------------------------------
# WINDOWS DPAPI
# --------------------------------------------------

class DATA_BLOB(ctypes.Structure):

    _fields_ = [
        ("cbData", wintypes.DWORD),
        ("pbData", ctypes.POINTER(ctypes.c_byte))
    ]


def _get_crypt32():

    if os.name != "nt":
        raise RuntimeError(
            "DPAPI is available only on Windows."
        )

    crypt32 = ctypes.WinDLL(
        "Crypt32.dll",
        use_last_error=True
    )

    kernel32 = ctypes.WinDLL(
        "Kernel32.dll",
        use_last_error=True
    )

    crypt32.CryptProtectData.argtypes = [
        ctypes.POINTER(DATA_BLOB),
        wintypes.LPCWSTR,
        ctypes.POINTER(DATA_BLOB),
        ctypes.c_void_p,
        ctypes.c_void_p,
        wintypes.DWORD,
        ctypes.POINTER(DATA_BLOB)
    ]

    crypt32.CryptProtectData.restype = wintypes.BOOL

    crypt32.CryptUnprotectData.argtypes = [
        ctypes.POINTER(DATA_BLOB),
        ctypes.POINTER(wintypes.LPWSTR),
        ctypes.POINTER(DATA_BLOB),
        ctypes.c_void_p,
        ctypes.c_void_p,
        wintypes.DWORD,
        ctypes.POINTER(DATA_BLOB)
    ]

    crypt32.CryptUnprotectData.restype = wintypes.BOOL

    kernel32.LocalFree.argtypes = [
        ctypes.c_void_p
    ]

    kernel32.LocalFree.restype = ctypes.c_void_p

    return crypt32, kernel32


def _create_blob(data):

    buffer = ctypes.create_string_buffer(data)

    blob = DATA_BLOB(
        len(data),
        ctypes.cast(
            buffer,
            ctypes.POINTER(ctypes.c_byte)
        )
    )

    return blob, buffer


def _protect_data(data):

    crypt32, kernel32 = _get_crypt32()

    input_blob, input_buffer = _create_blob(data)

    output_blob = DATA_BLOB()

    success = crypt32.CryptProtectData(
        ctypes.byref(input_blob),
        None,
        None,
        None,
        None,
        1,  # CRYPTPROTECT_UI_FORBIDDEN
        ctypes.byref(output_blob)
    )

    if not success:

        error_code = ctypes.get_last_error()

        raise RuntimeError(
            "DPAPI encryption failed. Windows error: {}".format(
                error_code
            )
        )

    try:

        encrypted = ctypes.string_at(
            output_blob.pbData,
            output_blob.cbData
        )

        return encrypted

    finally:

        kernel32.LocalFree(
            output_blob.pbData
        )


def _unprotect_data(data):

    crypt32, kernel32 = _get_crypt32()

    input_blob, input_buffer = _create_blob(data)

    output_blob = DATA_BLOB()

    success = crypt32.CryptUnprotectData(
        ctypes.byref(input_blob),
        None,
        None,
        None,
        None,
        1,  # CRYPTPROTECT_UI_FORBIDDEN
        ctypes.byref(output_blob)
    )

    if not success:

        error_code = ctypes.get_last_error()

        raise RuntimeError(
            "DPAPI decryption failed. Windows error: {}".format(
                error_code
            )
        )

    try:

        decrypted = ctypes.string_at(
            output_blob.pbData,
            output_blob.cbData
        )

        return decrypted

    finally:

        kernel32.LocalFree(
            output_blob.pbData
        )


# --------------------------------------------------
# PATH
# --------------------------------------------------

def get_secrets_path():

    current_dir = os.path.dirname(
        os.path.abspath(__file__)
    )

    project_root = os.path.dirname(
        os.path.dirname(current_dir)
    )

    config_dir = os.path.join(
        project_root,
        "config"
    )

    return os.path.join(
        config_dir,
        "ai_secrets.json"
    )


# --------------------------------------------------
# STORAGE
# --------------------------------------------------

def _load_secrets():

    path = get_secrets_path()

    if not os.path.exists(path):
        return {}

    with open(
        path,
        "r",
        encoding="utf-8"
    ) as file:

        data = json.load(file)

    if not isinstance(data, dict):
        raise ValueError(
            "Secrets file must contain a JSON object."
        )

    return data


def _save_secrets(secrets):

    path = get_secrets_path()

    config_dir = os.path.dirname(path)

    if not os.path.exists(config_dir):
        os.makedirs(config_dir)

    temp_path = None

    try:

        fd, temp_path = tempfile.mkstemp(
            prefix="ai_secrets_",
            suffix=".tmp",
            dir=config_dir
        )

        with os.fdopen(
            fd,
            "w",
            encoding="utf-8"
        ) as file:

            json.dump(
                secrets,
                file,
                indent=4,
                ensure_ascii=False
            )

        os.replace(
            temp_path,
            path
        )

        temp_path = None

    finally:

        if temp_path and os.path.exists(temp_path):

            try:
                os.remove(temp_path)

            except Exception:
                pass


# --------------------------------------------------
# SECRET OPERATIONS
# --------------------------------------------------

def set_api_key(provider_id, api_key):

    if not isinstance(provider_id, str):
        raise ValueError(
            "Provider ID must be a string."
        )

    provider_id = provider_id.strip().lower()

    if not provider_id:
        raise ValueError(
            "Provider ID cannot be empty."
        )

    if not isinstance(api_key, str):
        raise ValueError(
            "API Key must be a string."
        )

    api_key = api_key.strip()

    if not api_key:
        raise ValueError(
            "API Key cannot be empty."
        )

    encrypted = _protect_data(
        api_key.encode("utf-8")
    )

    encoded = base64.b64encode(
        encrypted
    ).decode("ascii")

    secrets = _load_secrets()

    secrets[provider_id] = encoded

    _save_secrets(secrets)

    return True


def get_api_key(provider_id):

    provider_id = provider_id.strip().lower()

    secrets = _load_secrets()

    if provider_id not in secrets:
        raise KeyError(
            "API Key not found for provider."
        )

    encoded = secrets[provider_id]

    encrypted = base64.b64decode(
        encoded.encode("ascii")
    )

    decrypted = _unprotect_data(
        encrypted
    )

    return decrypted.decode("utf-8")


def has_api_key(provider_id):

    provider_id = provider_id.strip().lower()

    secrets = _load_secrets()

    return provider_id in secrets


def delete_api_key(provider_id):

    provider_id = provider_id.strip().lower()

    secrets = _load_secrets()

    if provider_id not in secrets:
        return False

    del secrets[provider_id]

    _save_secrets(secrets)

    return True


def list_secret_providers():

    secrets = _load_secrets()

    return sorted(
        secrets.keys()
    )