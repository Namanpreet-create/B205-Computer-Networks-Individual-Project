
import sys
import socket
import threading
import time
import tempfile
import unittest

from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from server.server import MessagingServer
from client.client import MessagingClient

from database.database import Database
from database.models import DatabaseModels

from common.message_types import (
    TEXT_MESSAGE,
    DELIVERY_STATUS,
    ERROR_MESSAGE
)


class TestClientPrivateMessaging(unittest.TestCase):

    def setUp(self):
        self.temporary_directory = tempfile.TemporaryDirectory()

        database_path = (
            Path(self.temporary_directory.name) / "client_messaging.db"
        )

        database = Database(database_path)
        self.database_models = DatabaseModels(database)

        self.server = MessagingServer()
        self.server.database = self.database_models

        self.server_thread = threading.Thread(
            target=self.server.start,
            daemon=True
        )
        self.server_thread.start()

        self.clients = []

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

    def create_client(self):
        client = MessagingClient()
        self.clients.append(client)

        connected = client.connect()

        self.assertTrue(
            connected,
            "Client could not connect to the messaging server."
        )

        return client

    def register_user(self, username, password):
        client = self.create_client()

        response = client.register(username, password)

        self.assertIsNotNone(response)

        self.assertEqual(
            response.get("status"),
            "success",
            f"Registration failed: {response}"
        )

        self.assertTrue(client.authenticated)
        self.assertIsNotNone(client.user_id)

        return client

    def tearDown(self):
        for client in self.clients:
            try:
                client.close_connection()
            except OSError:
                pass

        self.server.stop()
        self.server_thread.join(timeout=5)

        self.temporary_directory.cleanup()

    def test_successful_private_message(self):

        print("\nTEST 1: SUCCESSFUL PRIVATE MESSAGE")

        # Register two users.
        sender = self.register_user(
            "sender_" + str(int(time.time() * 1000)),
            "SenderPass123!"
        )

        receiver = self.register_user(
            "receiver_" + str(int(time.time() * 1000)),
            "ReceiverPass123!"
        )

        print("PASSED: Both users registered and authenticated.")

        # Add mutual contact relationship.
        self.database_models.add_contact(
            sender.user_id,
            receiver.user_id
        )

        print("PASSED: Mutual contact relationship created.")

        # Send private message.
        message_content = "Hello! This is a private test message."

        send_result = sender.send_text_message(
            receiver.user_id,
            message_content
        )

        self.assertTrue(
            send_result,
            "Sender could not transmit the private message."
        )

        print("PASSED: Sender transmitted the private message.")

        # Receive message at recipient.
        received_message = receiver.receive_response()

        self.assertIsNotNone(
            received_message,
            "Recipient did not receive the private message."
        )

        self.assertEqual(
            received_message.get("type"),
            TEXT_MESSAGE
        )

        self.assertEqual(
            received_message.get("sender_id"),
            sender.user_id
        )

        self.assertEqual(
            received_message.get("content"),
            message_content
        )

        print("PASSED: Recipient received the correct message.")

        # Verify delivery confirmation.
        delivery_response = sender.receive_response()

        self.assertIsNotNone(
            delivery_response,
            "Sender did not receive a delivery response."
        )

        print("\nACTUAL DELIVERY RESPONSE:")
        print(delivery_response)

        self.assertEqual(
            delivery_response.get("type"),
            DELIVERY_STATUS
        )

        self.assertEqual(
            delivery_response.get("delivery_status"),
            "DELIVERED",
            f"Message was not confirmed as delivered: {delivery_response}"
        )

        print("PASSED: Message delivery confirmed as DELIVERED.")

        # Verify message storage in SQLite.
        conversation = self.database_models.get_conversation(
            sender.user_id,
            receiver.user_id
        )

        self.assertEqual(
            len(conversation),
            1,
            "Expected exactly one message in the conversation."
        )

        # Inspect actual database record and its column names.
        print("\nACTUAL DATABASE MESSAGE RECORD:")
        print(dict(conversation[0]))

        print("\nAVAILABLE DATABASE COLUMNS:")
        print(list(conversation[0].keys()))

        print("PASSED: Message record retrieved from SQLite.")

    def test_private_message_without_contact(self):

        print("\nTEST 2: MESSAGE TO NON-CONTACT USER")

        # Register two users without adding them as contacts.
        sender = self.register_user(
            "sender_nc_" + str(int(time.time() * 1000)),
            "SenderPass123!"
        )

        receiver = self.register_user(
            "receiver_nc_" + str(int(time.time() * 1000)),
            "ReceiverPass123!"
        )

        print("PASSED: Both users registered successfully.")

        # Attempt to send message without contact relationship.
        send_result = sender.send_text_message(
            receiver.user_id,
            "This message should be rejected."
        )

        self.assertTrue(
            send_result,
            "The client could not transmit the test request."
        )

        # Receive server rejection.
        error_response = sender.receive_response()

        self.assertIsNotNone(
            error_response,
            "Sender did not receive an error response."
        )

        self.assertEqual(
            error_response.get("type"),
            ERROR_MESSAGE
        )

        self.assertEqual(
            error_response.get("status"),
            "error"
        )

        print("PASSED: Server rejected messaging to a non-contact user.")

        # Verify rejected message was not stored.
        conversation = self.database_models.get_conversation(
            sender.user_id,
            receiver.user_id
        )

        self.assertEqual(
            len(conversation),
            0,
            "Rejected message should not be stored in the database."
        )

        print("PASSED: Rejected message was not stored in SQLite.")


if __name__ == "__main__":
    unittest.main(verbosity=2)
