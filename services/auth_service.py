"""Compatibility imports for authentication before core.auth became canonical."""

from core.auth import (
    credentials_configured,
    hash_password,
    is_authenticated,
    login,
    logout,
    verify_credentials as authenticate,
    verify_password,
)

__all__ = [
    "authenticate",
    "credentials_configured",
    "hash_password",
    "is_authenticated",
    "login",
    "logout",
    "verify_password",
]
