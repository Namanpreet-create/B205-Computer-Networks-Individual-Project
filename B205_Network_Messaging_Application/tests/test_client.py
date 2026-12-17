
import sys
import threading
import time
import uuid
from pathlib import Path

# Add project root to Python import path.
PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from server.server import MessagingServer
from client.client import MessagingClient

from common.message_types import PONG_MESSAGE


def test_client_communication():

    print("B205 CLIENT-SERVER COMMUNICATION TEST")
    print("-------------------------------------")

    server = MessagingServer()

    server_thread = threading.Thread(
        target=server.start,
        daemon=True
    )

    server_thread.start()

    client = MessagingClient()

    try:

        # TEST 1: CLIENT CONNECTION
        print("\nTEST 1: CLIENT CONNECTION")

        connected = False

        for attempt in range(20):

            if client.connect():
                connected = True
                break

            time.sleep(0.25)

        assert connected, "Client could not connect to server."

        print("PASSED: Client connected to the TCP server.")

        # TEST 2: USER REGISTRATION
        print("\nTEST 2: USER REGISTRATION")

        unique_username = (
            "clienttest_" + uuid.uuid4().hex[:8]
        )

        registration_response = client.register(
            unique_username,
            "ClientPass123!"
        )

        assert registration_response is not None, (
            "No response received from registration."
        )

        assert registration_response.get("status") == "success", (
            f"Registration failed: {registration_response}"
        )

        assert client.authenticated is True, (
            "Client authentication state was not updated."
        )

        assert client.user_id is not None, (
            "Authenticated user ID was not stored."
        )

        assert client.username == unique_username, (
            "Authenticated username was not stored correctly."
        )

        print(
            "PASSED: Client registered and authenticated successfully."
        )

        # TEST 3: PING MESSAGE
        print("\nTEST 3: PING MESSAGE")

        sent = client.ping_server()

        assert sent is True, (
            "PING message could not be sent."
        )

        print("PASSED: Client sent PING message.")

        # TEST 4: PONG RESPONSE
        print("\nTEST 4: PONG RESPONSE")

        response = client.receive_response()

        assert response is not None
        assert response["type"] == PONG_MESSAGE
        assert response["status"] == "success"

        print("PASSED: Client received valid PONG response.")

        # TEST 5: CLIENT DISCONNECTION
        print("\nTEST 5: CLIENT DISCONNECTION")

        client.disconnect()

        assert client.connected is False
        assert client.authenticated is False
        assert client.user_id is None
        assert client.username is None

        print("PASSED: Client disconnected successfully.")

        print("\n-------------------------------------")
        print("ALL CLIENT-SERVER TESTS PASSED")

    finally:

        client.close_connection()

        server.stop()

        server_thread.join(timeout=5)

        print("\nTest cleanup completed.")


if __name__ == "__main__":
    test_client_communication()
