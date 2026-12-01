import hashlib
import hmac
import os
from base64 import b64decode, b64encode
from collections.abc import MutableMapping
from typing import Any

import streamlit as st


_HASH_ITERATIONS = 310_000


def _is_valid_password_hash(encoded_hash: str) -> bool:
    try:
        salt_text, digest_text = encoded_hash.split("$", 1)
        salt = b64decode(salt_text, validate=True)
        digest = b64decode(digest_text, validate=True)
    except (ValueError, TypeError):
        return False
    return len(salt) == 16 and len(digest) == hashlib.sha256().digest_size


def hash_password(password: str) -> str:
    if not isinstance(password, str) or not password:
        raise ValueError("Password tidak boleh kosong.")
    salt = os.urandom(16)
    digest = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt, _HASH_ITERATIONS
    )
    return f"{b64encode(salt).decode('ascii')}${b64encode(digest).decode('ascii')}"


def verify_password(password: str, encoded_hash: str) -> bool:
    if not isinstance(password, str) or not isinstance(encoded_hash, str):
        return False
    try:
        salt_text, digest_text = encoded_hash.split("$", 1)
        salt = b64decode(salt_text, validate=True)
        expected_digest = b64decode(digest_text, validate=True)
        actual_digest = hashlib.pbkdf2_hmac(
            "sha256", password.encode("utf-8"), salt, _HASH_ITERATIONS
        )
    except (ValueError, TypeError):
        return False
    return (
        len(salt) == 16
        and len(expected_digest) == hashlib.sha256().digest_size
        and hmac.compare_digest(actual_digest, expected_digest)
    )


def get_admin_credentials() -> tuple[str | None, str | None]:
    username = os.getenv("ADMIN_USERNAME", "").strip()
    password_hash = os.getenv("ADMIN_PASSWORD_HASH", "").strip()

    try:
        secrets = st.secrets
        if not username:
            username = str(secrets.get("ADMIN_USERNAME", "")).strip()
        if not password_hash:
            password_hash = str(secrets.get("ADMIN_PASSWORD_HASH", "")).strip()
    except (OSError, KeyError, RuntimeError):
        pass
    except Exception as exc:
        if "Secret" not in type(exc).__name__:
            raise
    if not _is_valid_password_hash(password_hash):
        password_hash = ""
    return username or None, password_hash or None


def credentials_configured() -> bool:
    username, password_hash = get_admin_credentials()
    return bool(username and password_hash)


def verify_credentials(username: str, password: str) -> bool:
    expected_username, expected_hash = get_admin_credentials()
    if not expected_username or not expected_hash:
        return False
    return (
        username.strip().lower() == expected_username.lower()
        and verify_password(password, expected_hash)
    )


def login(
    username: str,
    password: str,
    session_state: MutableMapping[str, Any] | None = None,
) -> bool:
    state = st.session_state if session_state is None else session_state
    if not username.strip() or not password or not verify_credentials(username, password):
        return False
    state["logged_in"] = True
    state["username"] = username.strip()
    return True


def logout(session_state: MutableMapping[str, Any] | None = None) -> None:
    state = st.session_state if session_state is None else session_state
    state.pop("logged_in", None)
    state.pop("username", None)
    state.pop("authenticated", None)


def is_authenticated(
    session_state: MutableMapping[str, Any] | None = None,
) -> bool:
    state = st.session_state if session_state is None else session_state
    return bool(state.get("logged_in"))


def require_workspace_access(
    session_state: MutableMapping[str, Any] | None = None,
) -> bool:
    if not is_authenticated(session_state):
        if session_state is not None:
            return False
        st.stop()
    return True
