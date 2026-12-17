
import sys
import socket
import threading
import time
import unittest
import tempfile
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from server.server import MessagingServer
from common.protocol import encode_message, receive_message

from database.database import Database
from database.models import DatabaseModels

from common.message_types import (
    REGISTER_MESSAGE,
    PING_MESSAGE,
    PONG_MESSAGE
)


class TestMessagingServer(unittest.TestCase):

    def setUp(self):
        # Create an isolated temporary database for this test.
        self.temporary_directory = tempfile.TemporaryDirectory()

        database_path = (
            Path(self.temporary_directory.name) / "server_test.db"
        )

        database = Database(database_path)
        self.database_models = DatabaseModels(database)

        # Configure the server to use the temporary database.
        self.server = MessagingServer()
        self.server.database = self.database_models

        self.server_thread = threading.Thread(
            target=self.server.start,
            daemon=True
        )

        self.server_thread.start()

        self.client_socket = None

        # Wait until the server accepts connections.
        for attempt in range(20):
            try:
                self.client_socket = socket.create_connection(
                    ("127.0.0.1", self.server.port),
                    timeout=2
                )
                break

            except OSError:
                time.sleep(0.25)

        self.assertIsNotNone(
            self.client_socket,
            "Could not connect to the server."
        )

        self.client_socket.settimeout(5)

    def tearDown(self):
        if self.client_socket is not None:
            self.client_socket.close()

        self.server.stop()
        self.server_thread.join(timeout=5)

        # Remove the temporary database after the server stops.
        self.temporary_directory.cleanup()

    def test_server_startup(self):
        print("\nTEST 1: SERVER STARTUP")

        self.assertIsNotNone(self.client_socket)

        print("PASSED: TCP server started successfully.")

    def test_client_connection(self):
        print("\nTEST 2: CLIENT CONNECTION")

        self.assertIsNotNone(self.client_socket)
        self.assertFalse(self.client_socket._closed)

        print("PASSED: Client connected to the server.")

    def test_authenticated_ping(self):
        print("\nTEST 3: AUTHENTICATED PING")

        # Register a test account in the temporary database.
        register_message = {
            "type": REGISTER_MESSAGE,
            "username": "server_test_user",
            "password": "TestPassword123"
        }

        self.client_socket.sendall(
            encode_message(register_message)
        )

        registration_response = receive_message(
            self.client_socket
        )

        self.assertEqual(
            registration_response["status"],
            "success"
        )

        # Send PING after successful authentication.
        self.client_socket.sendall(
            encode_message({
                "type": PING_MESSAGE
            })
        )

        response = receive_message(
            self.client_socket
        )

        self.assertEqual(response["type"], PONG_MESSAGE)
        self.assertEqual(response["status"], "success")

        print(
            "PASSED: Authenticated client received a valid PONG response."
        )


if __name__ == "__main__":
    unittest.main()
