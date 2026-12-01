import os
import unittest
from unittest.mock import patch

from core.auth import (
    hash_password,
    is_authenticated,
    login,
    logout,
    require_workspace_access,
    verify_password,
)


class AuthenticationTests(unittest.TestCase):
    def test_password_hash_round_trip_and_rejects_malformed_hash(self):
        encoded = hash_password("test-password")
        self.assertNotIn("test-password", encoded)
        self.assertTrue(verify_password("test-password", encoded))
        self.assertFalse(verify_password("wrong-password", encoded))
        self.assertFalse(verify_password("test-password", "not-a-hash"))

    def test_login_and_logout_use_session_state(self):
        encoded = hash_password("test-password")
        state = {}
        with patch.dict(
            os.environ,
            {"ADMIN_USERNAME": "test-admin", "ADMIN_PASSWORD_HASH": encoded},
        ):
            self.assertFalse(login("test-admin", "wrong-password", state))
            self.assertFalse(is_authenticated(state))
            self.assertFalse(require_workspace_access(state))
            self.assertTrue(login("test-admin", "test-password", state))
            self.assertTrue(is_authenticated(state))
            self.assertTrue(require_workspace_access(state))
            self.assertEqual(state["username"], "test-admin")

            logout(state)
            self.assertFalse(is_authenticated(state))
            self.assertNotIn("username", state)


if __name__ == "__main__":
    unittest.main()
