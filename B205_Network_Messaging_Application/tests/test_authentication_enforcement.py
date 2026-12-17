
import sys
import socket
import unittest
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from server.client_handler import ClientHandler
from common.protocol import encode_message, receive_message

from common.message_types import (
    PING_MESSAGE,
    LOGIN_MESSAGE,
    ERROR_MESSAGE,
    DISCONNECT_MESSAGE
)


class TestAuthenticationEnforcement(unittest.TestCase):

    def setUp(self):
        self.server_socket, self.client_socket = socket.socketpair()

        self.handler = ClientHandler(
            self.server_socket,
            ("127.0.0.1", 5001)
        )

        self.handler.start()

    def tearDown(self):
        self.handler.close_connection()
        self.client_socket.close()

        if self.handler.is_alive():
            self.handler.join(timeout=3)

    def test_unauthenticated_ping_rejected(self):
        print("\nTEST 1: UNAUTHENTICATED PING")

        self.client_socket.sendall(
            encode_message({
                "type": PING_MESSAGE
            })
        )

        response = receive_message(self.client_socket)

        self.assertEqual(response["type"], ERROR_MESSAGE)
        self.assertEqual(response["status"], "error")
        self.assertFalse(self.handler.authenticated)

        print("PASSED: Unauthenticated PING rejected.")

    def test_invalid_login_rejected(self):
        print("\nTEST 2: INVALID LOGIN")

        self.client_socket.sendall(
            encode_message({
                "type": LOGIN_MESSAGE,
                "username": "nonexistentuser",
                "password": "WrongPass123!"
            })
        )

        response = receive_message(self.client_socket)

        self.assertEqual(response["type"], ERROR_MESSAGE)
        self.assertEqual(response["status"], "error")
        self.assertFalse(self.handler.authenticated)

        print("PASSED: Invalid login rejected.")

    def test_client_disconnection(self):
        print("\nTEST 3: CLIENT DISCONNECTION")

        self.client_socket.sendall(
            encode_message({
                "type": DISCONNECT_MESSAGE
            })
        )

        self.handler.join(timeout=3)

        self.assertFalse(self.handler.is_alive())
        self.assertFalse(self.handler.running)

        print("PASSED: Client disconnected successfully.")


if __name__ == "__main__":
    unittest.main()
