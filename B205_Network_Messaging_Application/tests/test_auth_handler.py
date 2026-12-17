
import sys
import tempfile
import unittest
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from database.database import Database
from database.models import DatabaseModels
from server.auth_handler import AuthHandler
from common.message_types import (
    REGISTER_MESSAGE,
    LOGIN_MESSAGE,
    ERROR_MESSAGE
)


class TestAuthenticationHandler(unittest.TestCase):

    def setUp(self):
        self.temporary_directory = tempfile.TemporaryDirectory()

        database_path = (
            Path(self.temporary_directory.name) / "test_auth.db"
        )

        database = Database(database_path)
        database_models = DatabaseModels(database)

        self.auth_handler = AuthHandler(database_models)

    def tearDown(self):
        self.temporary_directory.cleanup()

    def test_user_registration(self):
        print("\nTEST 1: USER REGISTRATION")

        response = self.auth_handler.handle_authentication({
            "type": REGISTER_MESSAGE,
            "username": "testuser",
            "password": "TestPass123!"
        })

        self.assertEqual(response["status"], "success")
        self.assertEqual(response["type"], REGISTER_MESSAGE)

        print("PASSED: New user registered successfully.")

    def test_duplicate_registration(self):
        print("\nTEST 2: DUPLICATE REGISTRATION")

        self.auth_handler.handle_authentication({
            "type": REGISTER_MESSAGE,
            "username": "testuser",
            "password": "TestPass123!"
        })

        response = self.auth_handler.handle_authentication({
            "type": REGISTER_MESSAGE,
            "username": "testuser",
            "password": "TestPass123!"
        })

        self.assertEqual(response["status"], "error")
        self.assertEqual(response["type"], ERROR_MESSAGE)

        print("PASSED: Duplicate registration rejected.")

    def test_valid_login(self):
        print("\nTEST 3: VALID LOGIN")

        self.auth_handler.handle_authentication({
            "type": REGISTER_MESSAGE,
            "username": "testuser",
            "password": "TestPass123!"
        })

        response = self.auth_handler.handle_authentication({
            "type": LOGIN_MESSAGE,
            "username": "testuser",
            "password": "TestPass123!"
        })

        self.assertEqual(response["status"], "success")
        self.assertEqual(response["type"], LOGIN_MESSAGE)
        self.assertEqual(response["username"], "testuser")

        print("PASSED: Valid login accepted.")

    def test_invalid_login(self):
        print("\nTEST 4: INVALID LOGIN")

        self.auth_handler.handle_authentication({
            "type": REGISTER_MESSAGE,
            "username": "testuser",
            "password": "TestPass123!"
        })

        response = self.auth_handler.handle_authentication({
            "type": LOGIN_MESSAGE,
            "username": "testuser",
            "password": "WrongPassword123!"
        })

        self.assertEqual(response["status"], "error")
        self.assertEqual(response["type"], ERROR_MESSAGE)

        print("PASSED: Invalid password rejected.")


if __name__ == "__main__":
    unittest.main()
