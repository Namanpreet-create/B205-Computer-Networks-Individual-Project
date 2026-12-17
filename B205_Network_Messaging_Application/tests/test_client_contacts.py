
import unittest
from unittest.mock import MagicMock

from client.client import MessagingClient


class TestClientContactManagement(unittest.TestCase):

    def setUp(self):
        self.client = MessagingClient()
        self.client.connected = True
        self.client.authenticated = True
        self.client.user_id = 1
        self.client.send_message = MagicMock(return_value=True)

    def test_add_contact_success(self):
        result = self.client.add_contact(2)

        self.assertTrue(result)

        self.client.send_message.assert_called_once_with({
            "type": "CONTACT_ADD",
            "contact_user_id": 2
        })

    def test_remove_contact_success(self):
        result = self.client.remove_contact(2)

        self.assertTrue(result)

        self.client.send_message.assert_called_once_with({
            "type": "CONTACT_REMOVE",
            "contact_user_id": 2
        })

    def test_request_contact_list_success(self):
        result = self.client.request_contact_list()

        self.assertTrue(result)

        self.client.send_message.assert_called_once_with({
            "type": "CONTACT_LIST"
        })

    def test_add_contact_without_authentication(self):
        self.client.authenticated = False

        result = self.client.add_contact(2)

        self.assertFalse(result)
        self.client.send_message.assert_not_called()

    def test_remove_contact_without_authentication(self):
        self.client.authenticated = False

        result = self.client.remove_contact(2)

        self.assertFalse(result)
        self.client.send_message.assert_not_called()

    def test_request_contact_list_without_authentication(self):
        self.client.authenticated = False

        result = self.client.request_contact_list()

        self.assertFalse(result)
        self.client.send_message.assert_not_called()

    def test_invalid_contact_ids(self):
        invalid_ids = [
            None,
            0,
            -1,
            "2",
            True,
            2.5
        ]

        for contact_id in invalid_ids:

            with self.subTest(contact_id=contact_id):

                self.client.send_message.reset_mock()

                result = self.client.add_contact(contact_id)

                self.assertFalse(result)
                self.client.send_message.assert_not_called()

    def test_remove_invalid_contact_ids(self):
        invalid_ids = [
            None,
            0,
            -1,
            "2",
            True,
            2.5
        ]

        for contact_id in invalid_ids:

            with self.subTest(contact_id=contact_id):

                self.client.send_message.reset_mock()

                result = self.client.remove_contact(contact_id)

                self.assertFalse(result)
                self.client.send_message.assert_not_called()


if __name__ == "__main__":
    unittest.main(verbosity=2)
