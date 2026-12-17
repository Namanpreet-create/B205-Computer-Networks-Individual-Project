
import sys
import socket
import unittest
from pathlib import Path
from unittest.mock import patch

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from server.client_handler import ClientHandler
from common.protocol import receive_message
from common.message_types import (
    PING_MESSAGE,
    PONG_MESSAGE,
    DISCONNECT_MESSAGE,
    MESSAGE_HISTORY
)


class TestClientHandler(unittest.TestCase):

    def setUp(self):
        self.server_socket, self.client_socket = socket.socketpair()

        self.handler = ClientHandler(
            self.server_socket,
            ("127.0.0.1", 5000)
        )

    def tearDown(self):
        self.handler.close_connection()
        self.client_socket.close()

    def test_ping_message(self):
        print("\nTEST 1: PING MESSAGE")

        self.handler.authenticated = True
        self.handler.user_id = 1
        self.handler.username = "test_user"

        self.handler.handle_message({
            "type": PING_MESSAGE
        })

        response = receive_message(self.client_socket)

        self.assertEqual(response["type"], PONG_MESSAGE)
        self.assertEqual(response["status"], "success")

        print("PASSED: Server returned a valid PONG response.")

    def test_disconnection(self):
        print("\nTEST 2: DISCONNECTION")

        self.handler.handle_message({
            "type": DISCONNECT_MESSAGE
        })

        self.assertFalse(self.handler.running)

        print("PASSED: Client disconnection request processed.")

    def test_message_history(self):
        print("\nTEST 3: MESSAGE HISTORY")

        self.handler.authenticated = True
        self.handler.user_id = 1
        self.handler.username = "test_user"

        sample_messages = [
            {
                "message_id": 1,
                "sender_id": 1,
                "receiver_id": 2,
                "message_content": "Hello",
                "message_type": "TEXT",
                "delivery_status": "DELIVERED",
                "timestamp": "2026-12-17 10:00:00"
            },
            {
                "message_id": 2,
                "sender_id": 2,
                "receiver_id": 1,
                "message_content": "Hi there",
                "message_type": "TEXT",
                "delivery_status": "DELIVERED",
                "timestamp": "2026-12-17 10:01:00"
            }
        ]

        with patch.object(
            self.handler.database,
            "get_conversation",
            return_value=sample_messages
        ) as mock_history:

            self.handler.handle_message({
                "type": MESSAGE_HISTORY,
                "contact_user_id": 2
            })

            response = receive_message(self.client_socket)

        mock_history.assert_called_once_with(1, 2)

        self.assertEqual(response["type"], MESSAGE_HISTORY)
        self.assertEqual(response["status"], "success")
        self.assertEqual(response["contact_user_id"], 2)
        self.assertEqual(len(response["messages"]), 2)
        self.assertEqual(
            response["messages"][0]["message_content"],
            "Hello"
        )
        self.assertEqual(
            response["messages"][1]["message_content"],
            "Hi there"
        )

        print("PASSED: Server retrieved and returned conversation history.")


if __name__ == "__main__":
    unittest.main()
