
import sys
import socket
import threading
import time
import tempfile
import unittest
from pathlib import Path

# Add the project root to Python's import path.
PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from server.server import MessagingServer
from database.database import Database
from database.models import DatabaseModels

from common.protocol import encode_message, receive_message

from common.message_types import (
    REGISTER_MESSAGE,
    TEXT_MESSAGE,
    DELIVERY_STATUS,
    ERROR_MESSAGE
)


class TestPrivateMessaging(unittest.TestCase):

    def setUp(self):
        # Create a temporary database for each test.
        self.temporary_directory = tempfile.TemporaryDirectory()

        database_path = (
            Path(self.temporary_directory.name)
            / "private_messaging.db"
        )

        database = Database(database_path)
        self.database_models = DatabaseModels(database)

        # Start the server with the temporary database.
        self.server = MessagingServer()
        self.server.database = self.database_models

        self.server_thread = threading.Thread(
            target=self.server.start,
            daemon=True
        )

        self.server_thread.start()

        self.clients = []

        # Wait until the server is ready to accept connections.
        deadline = time.time() + 5

        while time.time() < deadline:
            try:
                test_socket = socket.create_connection(
                    ("127.0.0.1", self.server.port),
                    timeout=1
                )
                test_socket.close()
                break
            except OSError:
                time.sleep(0.1)
        else:
            self.fail("Server did not start within 5 seconds.")

    def connect_client(self):
        client_socket = socket.create_connection(
            ("127.0.0.1", self.server.port),
            timeout=5
        )

        client_socket.settimeout(5)
        self.clients.append(client_socket)

        return client_socket

    def register_user(self, username, password):
        client_socket = self.connect_client()

        client_socket.sendall(
            encode_message({
                "type": REGISTER_MESSAGE,
                "username": username,
                "password": password
            })
        )

        response = receive_message(client_socket)

        self.assertEqual(
            response["status"],
            "success",
            f"Registration failed: {response}"
        )

        return client_socket, response["user_id"]

    def tearDown(self):
        # Close connected test clients.
        for client_socket in self.clients:
            try:
                client_socket.close()
            except OSError:
                pass

        # Stop the server and wait for its thread.
        self.server.stop()
        self.server_thread.join(timeout=5)

        # Remove the temporary database.
        self.temporary_directory.cleanup()

    def test_online_private_message_delivery(self):

        print("\nTEST 1: ONLINE PRIVATE MESSAGE DELIVERY")

        # Register two users.
        user_a_socket, user_a_id = self.register_user(
            "privateuser_a",
            "PrivatePass123!"
        )

        user_b_socket, user_b_id = self.register_user(
            "privateuser_b",
            "PrivatePass123!"
        )

        # Establish a mutual contact relationship.
        self.database_models.add_contact(
            user_a_id,
            user_b_id
        )

        # User A sends a private message to User B.
        message_content = "Hello, this is a private test message."

        user_a_socket.sendall(
            encode_message({
                "type": TEXT_MESSAGE,
                "receiver_id": user_b_id,
                "content": message_content
            })
        )

        # Verify that User B receives the message.
        received_message = receive_message(user_b_socket)

        self.assertEqual(
            received_message["type"],
            TEXT_MESSAGE
        )

        self.assertEqual(
            received_message["sender_id"],
            user_a_id
        )

        self.assertEqual(
            received_message["receiver_id"],
            user_b_id
        )

        self.assertEqual(
            received_message["content"],
            message_content
        )

        # Verify that User A receives delivery confirmation.
        delivery_response = receive_message(user_a_socket)

        self.assertEqual(
            delivery_response["type"],
            DELIVERY_STATUS
        )

        self.assertEqual(
            delivery_response["delivery_status"],
            "DELIVERED"
        )

        # Verify that the message is stored in SQLite.
        conversation = self.database_models.get_conversation(
            user_a_id,
            user_b_id
        )

        self.assertEqual(len(conversation), 1)

        self.assertEqual(
            conversation[0]["message_content"],
            message_content
        )

        self.assertEqual(
            conversation[0]["delivery_status"],
            "DELIVERED"
        )

        print(
            "PASSED: Private message delivered, stored and confirmed."
        )

    def test_message_rejected_without_mutual_contacts(self):

        print("\nTEST 2: MESSAGE REJECTION WITHOUT MUTUAL CONTACTS")

        # Register two users without adding them as contacts.
        user_a_socket, user_a_id = self.register_user(
            "isolateduser_a",
            "PrivatePass123!"
        )

        user_b_socket, user_b_id = self.register_user(
            "isolateduser_b",
            "PrivatePass123!"
        )

        # Attempt to send a message without mutual contacts.
        user_a_socket.sendall(
            encode_message({
                "type": TEXT_MESSAGE,
                "receiver_id": user_b_id,
                "content": "This message should be rejected."
            })
        )

        response = receive_message(user_a_socket)

        self.assertEqual(
            response["type"],
            ERROR_MESSAGE
        )

        self.assertEqual(
            response["status"],
            "error"
        )

        # Verify that no message was stored.
        conversation = self.database_models.get_conversation(
            user_a_id,
            user_b_id
        )

        self.assertEqual(len(conversation), 0)

        print(
            "PASSED: Message rejected because users are not mutual contacts."
        )

    def test_offline_message_storage(self):

        print("\nTEST 3: OFFLINE MESSAGE STORAGE")

        # Register two users.
        user_a_socket, user_a_id = self.register_user(
            "offlineuser_a",
            "PrivatePass123!"
        )

        user_b_socket, user_b_id = self.register_user(
            "offlineuser_b",
            "PrivatePass123!"
        )

        # Establish mutual contacts.
        self.database_models.add_contact(
            user_a_id,
            user_b_id
        )

        # Disconnect User B.
        user_b_socket.close()

        # Wait until the server removes User B from its online registry.
        deadline = time.time() + 5

        while time.time() < deadline:
            if self.server.get_online_client(user_b_id) is None:
                break
            time.sleep(0.1)
        else:
            self.fail("Server did not register User B as offline.")

        # User A sends a message while User B is offline.
        user_a_socket.sendall(
            encode_message({
                "type": TEXT_MESSAGE,
                "receiver_id": user_b_id,
                "content": "This message is for an offline user."
            })
        )

        response = receive_message(user_a_socket)

        self.assertEqual(
            response["type"],
            DELIVERY_STATUS
        )

        self.assertEqual(
            response["delivery_status"],
            "SENT"
        )

        # Verify that the message remains stored.
        conversation = self.database_models.get_conversation(
            user_a_id,
            user_b_id
        )

        self.assertEqual(len(conversation), 1)

        self.assertEqual(
            conversation[0]["delivery_status"],
            "SENT"
        )

        print(
            "PASSED: Message stored successfully for offline recipient."
        )


if __name__ == "__main__":
    unittest.main()
