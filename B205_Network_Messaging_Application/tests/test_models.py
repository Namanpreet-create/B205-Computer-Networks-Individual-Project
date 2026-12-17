
import tempfile
import unittest
from pathlib import Path

from database.database import Database
from database.models import DatabaseModels


class TestDatabaseModels(unittest.TestCase):

    def setUp(self):
        """
        Create a fresh temporary database for each test.
        """
        self.temp_directory = tempfile.TemporaryDirectory()

        database_path = (
            Path(self.temp_directory.name) / "test.db"
        )

        self.database = Database(database_path)

        self.models = DatabaseModels(self.database)

        # Register two users for testing.
        self.user_a = self.models.register_user(
            "Alice",
            "AlicePassword123"
        )

        self.user_b = self.models.register_user(
            "Bob",
            "BobPassword123"
        )

        # Establish mutual contact relationship.
        self.models.add_contact(
            self.user_a,
            self.user_b
        )

    def tearDown(self):
        """
        Remove the temporary database after each test.
        """
        self.temp_directory.cleanup()


    # TEST 1: USER REGISTRATION


    def test_user_registration(self):

        self.assertGreater(self.user_a, 0)
        self.assertGreater(self.user_b, 0)


    # TEST 2: USER AUTHENTICATION


    def test_valid_user_authentication(self):

        authenticated_user = self.models.authenticate_user(
            "Alice",
            "AlicePassword123"
        )

        self.assertIsNotNone(authenticated_user)

        self.assertEqual(
            authenticated_user["username"],
            "Alice"
        )

    def test_invalid_password_rejected(self):

        invalid_login = self.models.authenticate_user(
            "Alice",
            "IncorrectPassword123"
        )

        self.assertIsNone(invalid_login)


    # TEST 3: USER RETRIEVAL


    def test_user_retrieval_by_id(self):

        user = self.models.get_user_by_id(
            self.user_a
        )

        self.assertIsNotNone(user)

        self.assertEqual(
            user["username"],
            "Alice"
        )

    def test_user_retrieval_by_username(self):

        user = self.models.get_user_by_username(
            "Bob"
        )

        self.assertIsNotNone(user)

        self.assertEqual(
            user["user_id"],
            self.user_b
        )


    # TEST 4: CONTACT MANAGEMENT


    def test_contact_addition(self):

        contacts = self.models.get_contacts(
            self.user_a
        )

        self.assertEqual(len(contacts), 1)

        self.assertEqual(
            contacts[0]["username"],
            "Bob"
        )

    def test_contact_removal(self):

        self.models.remove_contact(
            self.user_a,
            self.user_b
        )

        contacts = self.models.get_contacts(
            self.user_a
        )

        self.assertEqual(len(contacts), 0)

        reverse_contacts = self.models.get_contacts(
            self.user_b
        )

        self.assertEqual(len(reverse_contacts), 0)


    # TEST 5: MESSAGE STORAGE


    def test_message_storage(self):

        message_id = self.models.save_message(
            self.user_a,
            self.user_b,
            "Hello Bob! This is a test message.",
            "TEXT"
        )

        self.assertGreater(message_id, 0)

        messages = self.models.get_conversation(
            self.user_a,
            self.user_b
        )

        self.assertEqual(len(messages), 1)

        self.assertEqual(
            messages[0]["message_content"],
            "Hello Bob! This is a test message."
        )


    # TEST 5A: MESSAGE SECURITY VALIDATION


    def test_message_rejected_without_mutual_contacts(self):

        self.models.remove_contact(
            self.user_a,
            self.user_b
        )

        with self.assertRaisesRegex(
            ValueError,
            "mutual contacts"
        ):

            self.models.save_message(
                self.user_a,
                self.user_b,
                "This message should be rejected.",
                "TEXT"
            )

    def test_message_allowed_after_contact_restoration(self):

        self.models.remove_contact(
            self.user_a,
            self.user_b
        )

        self.models.add_contact(
            self.user_a,
            self.user_b
        )

        message_id = self.models.save_message(
            self.user_a,
            self.user_b,
            "Contact relationship restored.",
            "TEXT"
        )

        self.assertGreater(message_id, 0)


    # TEST 5B: INVALID MESSAGE PARTICIPANTS

    def test_message_rejected_for_nonexistent_user(self):

        with self.assertRaisesRegex(
            ValueError,
            "does not exist"
        ):

            self.models.save_message(
                self.user_a,
                999999,
                "This message should not be stored.",
                "TEXT"
            )

    def test_message_rejected_when_sender_and_receiver_are_same(self):

        with self.assertRaisesRegex(
            ValueError,
            "cannot be the same"
        ):

            self.models.save_message(
                self.user_a,
                self.user_a,
                "Self-message test.",
                "TEXT"
            )


    # TEST 6: MESSAGE DELIVERY STATUS


    def test_message_delivery_status(self):

        message_id = self.models.save_message(
            self.user_a,
            self.user_b,
            "Delivery status test.",
            "TEXT"
        )

        status_updated = self.models.update_delivery_status(
            message_id,
            "DELIVERED"
        )

        self.assertTrue(status_updated)

        messages = self.models.get_conversation(
            self.user_a,
            self.user_b
        )

        self.assertEqual(
            messages[0]["delivery_status"],
            "DELIVERED"
        )


    # TEST 7: FILE TRANSFER RECORDS


    def test_file_transfer_record_creation(self):

        file_id = self.models.save_file_transfer(
            self.user_a,
            self.user_b,
            "photo.jpg",
            "IMAGE",
            "uploads/images/photo.jpg",
            102400
        )

        self.assertGreater(file_id, 0)

        file_history = self.models.get_file_history(
            self.user_a,
            self.user_b
        )

        self.assertEqual(len(file_history), 1)

        self.assertEqual(
            file_history[0]["filename"],
            "photo.jpg"
        )

    # TEST 8: FILE DELIVERY STATUS


    def test_file_delivery_status(self):

        file_id = self.models.save_file_transfer(
            self.user_a,
            self.user_b,
            "photo.jpg",
            "IMAGE",
            "uploads/images/photo.jpg",
            102400
        )

        status_updated = self.models.update_file_status(
            file_id,
            "DELIVERED"
        )

        self.assertTrue(status_updated)

        file_history = self.models.get_file_history(
            self.user_a,
            self.user_b
        )

        self.assertEqual(
            file_history[0]["transfer_status"],
            "DELIVERED"
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
