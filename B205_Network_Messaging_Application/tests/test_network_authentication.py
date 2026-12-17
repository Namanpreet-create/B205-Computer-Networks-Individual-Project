
import sys
import threading
import time
import tempfile
import unittest
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT_ROOT))

from server.server import MessagingServer
from client.client import MessagingClient
from database.database import Database
from database.models import DatabaseModels

from common.message_types import (
    REGISTER_MESSAGE,
    LOGIN_MESSAGE,
    ERROR_MESSAGE
)


class TestNetworkAuthentication(unittest.TestCase):

    def setUp(self):
        self.temporary_directory = tempfile.TemporaryDirectory()

        database_path = (
            Path(self.temporary_directory.name) / "network_auth.db"
        )

        database = Database(database_path)
        self.database_models = DatabaseModels(database)

        self.server = MessagingServer()

        # Make the server and its client handlers use the temporary database.
        self.server.database = self.database_models

        self.server_thread = threading.Thread(
            target=self.server.start,
            daemon=True
        )

        self.server_thread.start()

        self.client = MessagingClient()

        connected = False

        for attempt in range(20):
            if self.client.connect():
                connected = True
                break

            time.sleep(0.25)

        self.assertTrue(connected, "Client connection failed.")

    def tearDown(self):
        if self.client is not None:
            self.client.close_connection()

        self.server.stop()
        self.server_thread.join(timeout=5)

        self.temporary_directory.cleanup()

    def test_network_registration(self):
        print("\nTEST 1: NETWORK REGISTRATION")

        registration = {
            "type": REGISTER_MESSAGE,
            "username": "networkuser",
            "password": "NetworkPass123!"
        }

        self.assertTrue(self.client.send_message(registration))

        response = self.client.receive_response()

        self.assertEqual(response["status"], "success")
        self.assertEqual(response["type"], REGISTER_MESSAGE)

        print("PASSED: User registered through TCP.")

    def test_valid_network_login(self):
        print("\nTEST 2: VALID NETWORK LOGIN")

        self.client.send_message({
            "type": REGISTER_MESSAGE,
            "username": "networkuser",
            "password": "NetworkPass123!"
        })

        registration_response = self.client.receive_response()
        self.assertEqual(registration_response["status"], "success")

        self.client.close_connection()

        self.client = MessagingClient()
        self.assertTrue(self.client.connect())

        login = {
            "type": LOGIN_MESSAGE,
            "username": "networkuser",
            "password": "NetworkPass123!"
        }

        self.assertTrue(self.client.send_message(login))

        response = self.client.receive_response()

        self.assertEqual(response["status"], "success")
        self.assertEqual(response["type"], LOGIN_MESSAGE)

        print("PASSED: User logged in through TCP.")

    def test_invalid_network_login(self):
        print("\nTEST 3: INVALID NETWORK LOGIN")

        self.client.send_message({
            "type": REGISTER_MESSAGE,
            "username": "networkuser",
            "password": "NetworkPass123!"
        })

        registration_response = self.client.receive_response()
        self.assertEqual(registration_response["status"], "success")

        self.client.close_connection()

        self.client = MessagingClient()
        self.assertTrue(self.client.connect())

        invalid_login = {
            "type": LOGIN_MESSAGE,
            "username": "networkuser",
            "password": "IncorrectPass123!"
        }

        self.assertTrue(self.client.send_message(invalid_login))

        response = self.client.receive_response()

        self.assertEqual(response["status"], "error")
        self.assertEqual(response["type"], ERROR_MESSAGE)

        print("PASSED: Invalid network login rejected.")

    def test_tcp_connection(self):
        print("\nTEST 4: TCP CONNECTION")

        self.assertTrue(self.client.client_socket is not None)

        print("PASSED: Client connected to server.")


if __name__ == "__main__":
    unittest.main()
