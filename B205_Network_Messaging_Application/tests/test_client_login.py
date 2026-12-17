
import sys
import threading
import time
import uuid
import tempfile
import unittest

from pathlib import Path

# Add project root to Python import path.
PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from server.server import MessagingServer
from client.client import MessagingClient

from database.database import Database
from database.models import DatabaseModels


class TestClientLogin(unittest.TestCase):

    def setUp(self):

        # Create an isolated temporary database.
        self.temporary_directory = tempfile.TemporaryDirectory()

        database_path = (
            Path(self.temporary_directory.name)
            / "client_login.db"
        )

        database = Database(database_path)
        self.database_models = DatabaseModels(database)

        # Start server using the temporary database.
        self.server = MessagingServer()
        self.server.database = self.database_models

        self.server_thread = threading.Thread(
            target=self.server.start,
            daemon=True
        )

        self.server_thread.start()

        self.clients = []

        # Wait until the server is ready.
        deadline = time.time() + 5

        while time.time() < deadline:

            try:

                test_socket = __import__("socket").create_connection(
                    ("127.0.0.1", self.server.port),
                    timeout=1
                )

                test_socket.close()
                break

            except OSError:
                time.sleep(0.1)

        else:
            self.fail("Server did not start within 5 seconds.")

    def create_client(self):

        client = MessagingClient()

        self.clients.append(client)

        connected = client.connect()

        self.assertTrue(
            connected,
            "Client could not connect to server."
        )

        return client

    def tearDown(self):

        # Close all test clients.
        for client in self.clients:

            try:
                client.close_connection()

            except OSError:
                pass

        # Stop server.
        self.server.stop()

        self.server_thread.join(timeout=5)

        # Remove temporary database.
        self.temporary_directory.cleanup()

    def test_successful_client_login(self):

        print("\nTEST 1: SUCCESSFUL CLIENT LOGIN")

        username = "loginuser_" + uuid.uuid4().hex[:8]
        password = "LoginPass123!"

        # Register user using the first client.
        registration_client = self.create_client()

        registration_response = registration_client.register(
            username,
            password
        )

        self.assertIsNotNone(registration_response)

        self.assertEqual(
            registration_response.get("status"),
            "success"
        )

        registered_user_id = registration_client.user_id

        print("PASSED: User registered successfully.")

        # Disconnect the registration client.
        registration_client.disconnect()

        print("Registration client disconnected.")

        # Connect a second client.
        login_client = self.create_client()

        # Log in using previously registered credentials.
        login_response = login_client.login(
            username,
            password
        )

        self.assertIsNotNone(login_response)

        self.assertEqual(
            login_response.get("status"),
            "success",
            f"Login failed: {login_response}"
        )

        print("PASSED: Existing user logged in successfully.")

        # Verify authenticated session information.
        self.assertTrue(login_client.authenticated)

        self.assertEqual(
            login_client.user_id,
            registered_user_id
        )

        self.assertEqual(
            login_client.username,
            username
        )

        print("PASSED: Login session information verified.")

        # Disconnect logged-in client.
        login_client.disconnect()

        self.assertFalse(login_client.authenticated)
        self.assertIsNone(login_client.user_id)
        self.assertIsNone(login_client.username)

        print("PASSED: Login client disconnected successfully.")

    def test_invalid_client_login(self):

        print("\nTEST 2: INVALID CLIENT LOGIN")

        username = "invaliduser_" + uuid.uuid4().hex[:8]
        password = "CorrectPass123!"

        # Register user.
        registration_client = self.create_client()

        registration_response = registration_client.register(
            username,
            password
        )

        self.assertEqual(
            registration_response.get("status"),
            "success"
        )

        registration_client.disconnect()

        # Connect another client.
        login_client = self.create_client()

        # Attempt login with incorrect password.
        login_response = login_client.login(
            username,
            "IncorrectPass123!"
        )

        self.assertIsNotNone(login_response)

        self.assertEqual(
            login_response.get("status"),
            "error"
        )

        # Verify that authentication was not granted.
        self.assertFalse(login_client.authenticated)

        self.assertIsNone(login_client.user_id)

        self.assertIsNone(login_client.username)

        print("PASSED: Invalid credentials correctly rejected.")

        login_client.disconnect()


if __name__ == "__main__":
    unittest.main(verbosity=2)
