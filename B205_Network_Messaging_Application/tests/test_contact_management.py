
import unittest
from unittest.mock import MagicMock

from server.client_handler import ClientHandler

from common.message_types import (
    CONTACT_ADD,
    CONTACT_REMOVE,
    CONTACT_LIST,
    ERROR_MESSAGE
)


class TestContactManagement(unittest.TestCase):

    def setUp(self):

        self.mock_socket = MagicMock()
        self.mock_database = MagicMock()

        self.handler = ClientHandler(
            client_socket=self.mock_socket,
            client_address=("127.0.0.1", 5000),
            database_models=self.mock_database
        )

        # Simulate an authenticated user.
        self.handler.authenticated = True
        self.handler.user_id = 6
        self.handler.username = "guiuser02"

        # Capture server responses without using a real socket.
        self.handler.send_response = MagicMock(return_value=True)

    # TEST 1: ADD CONTACT SUCCESSFULLY

    def test_add_contact_success(self):

        self.mock_database.add_contact.return_value = True

        self.mock_database.get_user_by_id.return_value = {
            "user_id": 7,
            "username": "guiuser03",
            "created_at": "2026-12-17"
        }

        self.handler.handle_contact_add({
            "type": CONTACT_ADD,
            "contact_user_id": 7
        })

        self.mock_database.add_contact.assert_called_once_with(
            6,
            7
        )

        response = self.handler.send_response.call_args[0][0]

        self.assertEqual(response["type"], CONTACT_ADD)
        self.assertEqual(response["status"], "success")
        self.assertEqual(response["contact"]["user_id"], 7)

    # TEST 2: REJECT INVALID CONTACT ID

    def test_add_contact_invalid_id(self):

        self.handler.handle_contact_add({
            "type": CONTACT_ADD,
            "contact_user_id": "invalid"
        })

        self.mock_database.add_contact.assert_not_called()

        response = self.handler.send_response.call_args[0][0]

        self.assertEqual(response["type"], ERROR_MESSAGE)
        self.assertEqual(response["status"], "error")

    # TEST 3: HANDLE DUPLICATE CONTACT

    def test_add_duplicate_contact(self):

        self.mock_database.add_contact.side_effect = ValueError(
            "Contact already exists."
        )

        self.handler.handle_contact_add({
            "type": CONTACT_ADD,
            "contact_user_id": 7
        })

        response = self.handler.send_response.call_args[0][0]

        self.assertEqual(response["type"], ERROR_MESSAGE)
        self.assertEqual(response["message"], "Contact already exists.")

    # TEST 4: REMOVE CONTACT SUCCESSFULLY

    def test_remove_contact_success(self):

        self.mock_database.remove_contact.return_value = True

        self.handler.handle_contact_remove({
            "type": CONTACT_REMOVE,
            "contact_user_id": 7
        })

        self.mock_database.remove_contact.assert_called_once_with(
            6,
            7
        )

        response = self.handler.send_response.call_args[0][0]

        self.assertEqual(response["type"], CONTACT_REMOVE)
        self.assertEqual(response["status"], "success")
        self.assertEqual(response["contact_user_id"], 7)

    # TEST 5: PREVENT REMOVING SELF

    def test_remove_self_contact(self):

        self.handler.handle_contact_remove({
            "type": CONTACT_REMOVE,
            "contact_user_id": 6
        })

        self.mock_database.remove_contact.assert_not_called()

        response = self.handler.send_response.call_args[0][0]

        self.assertEqual(response["type"], ERROR_MESSAGE)

    # TEST 6: RETRIEVE CONTACT LIST

    def test_retrieve_contact_list(self):

        expected_contacts = [
            {"user_id": 7, "username": "guiuser03"},
            {"user_id": 8, "username": "anotheruser"}
        ]

        self.mock_database.get_contacts.return_value = (
            expected_contacts
        )

        self.handler.handle_contact_list()

        self.mock_database.get_contacts.assert_called_once_with(6)

        response = self.handler.send_response.call_args[0][0]

        self.assertEqual(response["type"], CONTACT_LIST)
        self.assertEqual(response["status"], "success")
        self.assertEqual(response["contacts"], expected_contacts)

    # TEST 7: PREVENT UNAUTHENTICATED CONTACT ACCESS

    def test_unauthenticated_contact_request(self):

        self.handler.authenticated = False

        self.handler.handle_contact_list()

        self.mock_database.get_contacts.assert_not_called()

        response = self.handler.send_response.call_args[0][0]

        self.assertEqual(response["type"], ERROR_MESSAGE)
        self.assertEqual(response["status"], "error")

    # TEST 8: VERIFY CONTACT REQUEST ROUTING

    def test_contact_add_request_routing(self):

        self.mock_database.add_contact.return_value = True

        self.mock_database.get_user_by_id.return_value = {
            "user_id": 7,
            "username": "guiuser03",
            "created_at": "2026-12-17"
        }

        self.handler.handle_message({
            "type": CONTACT_ADD,
            "contact_user_id": 7
        })

        self.mock_database.add_contact.assert_called_once_with(
            6,
            7
        )

        response = self.handler.send_response.call_args[0][0]

        self.assertEqual(response["type"], CONTACT_ADD)
        self.assertEqual(response["status"], "success")


if __name__ == "__main__":
    unittest.main(verbosity=2)
