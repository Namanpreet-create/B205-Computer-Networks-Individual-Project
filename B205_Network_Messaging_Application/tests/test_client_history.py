
import unittest
from unittest.mock import patch

from client.client import MessagingClient
from common.message_types import MESSAGE_HISTORY


class TestClientMessageHistory(unittest.TestCase):

    def setUp(self):
        self.client = MessagingClient()
        self.client.connected = True
        self.client.authenticated = True
        self.client.user_id = 6
        self.client.username = "guiuser02"

    def test_request_message_history(self):

        print("\nTEST 1: REQUEST MESSAGE HISTORY")

        with patch.object(
            self.client,
            "send_message",
            return_value=True
        ) as mock_send:

            result = self.client.request_message_history(7)

        self.assertTrue(result)

        mock_send.assert_called_once_with({
            "type": MESSAGE_HISTORY,
            "contact_user_id": 7
        })

        print("PASSED: Correct conversation-history request sent.")

    def test_history_requires_authentication(self):

        print("\nTEST 2: HISTORY AUTHENTICATION")

        self.client.authenticated = False

        with patch.object(
            self.client,
            "send_message"
        ) as mock_send:

            result = self.client.request_message_history(7)

        self.assertFalse(result)
        mock_send.assert_not_called()

        print("PASSED: Unauthenticated history request rejected.")

    def test_invalid_contact_id(self):

        print("\nTEST 3: INVALID CONTACT ID")

        invalid_ids = [0, -1, "7", None, True]

        with patch.object(
            self.client,
            "send_message"
        ) as mock_send:

            for contact_id in invalid_ids:

                result = self.client.request_message_history(
                    contact_id
                )

                self.assertFalse(result)

        mock_send.assert_not_called()

        print("PASSED: Invalid contact IDs rejected.")


if __name__ == "__main__":
    unittest.main()
