
import sqlite3
from contextlib import contextmanager

from database.database import Database
from common.security import hash_password, verify_password
from common.validators import (
    validate_username,
    validate_password,
    validate_message,
    validate_filename
)


class DatabaseModels:

    def __init__(self, database=None):
        if database is not None:
            self.database = database
        else:
            self.database = Database()

        self.database.initialise_database()

    @contextmanager
    def get_connection(self):
        connection = self.database.get_connection()

        try:
            yield connection
            connection.commit()

        except Exception:
            connection.rollback()
            raise

        finally:
            connection.close()

    # ---------------- USER MANAGEMENT ----------------

    def register_user(self, username, password):
        username = username.strip() if isinstance(username, str) else username

        if not validate_username(username):
            raise ValueError("Invalid username.")

        if not validate_password(password):
            raise ValueError("Password must contain 8-128 characters.")

        password_hash = hash_password(password)

        try:
            with self.get_connection() as connection:
                cursor = connection.execute(
                    """
                    INSERT INTO users (username, password_hash)
                    VALUES (?, ?)
                    """,
                    (username, password_hash)
                )

                return cursor.lastrowid

        except sqlite3.IntegrityError:
            raise ValueError("Username already exists.")

    def authenticate_user(self, username, password):
        with self.get_connection() as connection:
            user = connection.execute(
                """
                SELECT *
                FROM users
                WHERE username = ?
                """,
                (username,)
            ).fetchone()

        if user and verify_password(password, user["password_hash"]):
            return {
                "user_id": user["user_id"],
                "username": user["username"],
                "created_at": user["created_at"]
            }

        return None

    def get_user_by_username(self, username):
        with self.get_connection() as connection:
            user = connection.execute(
                """
                SELECT user_id, username, created_at
                FROM users
                WHERE username = ?
                """,
                (username,)
            ).fetchone()

        return dict(user) if user else None

    def get_user_by_id(self, user_id):
        with self.get_connection() as connection:
            user = connection.execute(
                """
                SELECT user_id, username, created_at
                FROM users
                WHERE user_id = ?
                """,
                (user_id,)
            ).fetchone()

        return dict(user) if user else None

    # ---------------- CONTACT MANAGEMENT ----------------

    def add_contact(self, user_id, contact_user_id):
        if user_id == contact_user_id:
            raise ValueError("You cannot add yourself as a contact.")

        with self.get_connection() as connection:
            users = connection.execute(
                """
                SELECT user_id
                FROM users
                WHERE user_id IN (?, ?)
                """,
                (user_id, contact_user_id)
            ).fetchall()

            if len(users) != 2:
                raise ValueError("One or both users do not exist.")

            try:
                connection.execute(
                    """
                    INSERT INTO contacts (user_id, contact_user_id)
                    VALUES (?, ?)
                    """,
                    (user_id, contact_user_id)
                )

                connection.execute(
                    """
                    INSERT INTO contacts (user_id, contact_user_id)
                    VALUES (?, ?)
                    """,
                    (contact_user_id, user_id)
                )

            except sqlite3.IntegrityError:
                raise ValueError("Contact already exists.")

        return True

    def remove_contact(self, user_id, contact_user_id):
        with self.get_connection() as connection:
            connection.execute(
                """
                DELETE FROM contacts
                WHERE (user_id = ? AND contact_user_id = ?)
                   OR (user_id = ? AND contact_user_id = ?)
                """,
                (
                    user_id,
                    contact_user_id,
                    contact_user_id,
                    user_id
                )
            )

        return True

    def get_contacts(self, user_id):
        with self.get_connection() as connection:
            contacts = connection.execute(
                """
                SELECT users.user_id, users.username
                FROM contacts
                JOIN users
                    ON contacts.contact_user_id = users.user_id
                WHERE contacts.user_id = ?
                ORDER BY users.username
                """,
                (user_id,)
            ).fetchall()

        return [dict(contact) for contact in contacts]

    # ---------------- MESSAGE MANAGEMENT ----------------

    def validate_message_participants(self, sender_id, receiver_id):

        # Prevent users from sending messages to themselves.
        if sender_id == receiver_id:
            raise ValueError(
                "Sender and receiver cannot be the same."
            )

        with self.get_connection() as connection:

            # Verify that both sender and receiver exist.
            users = connection.execute(
                """
                SELECT COUNT(*)
                FROM users
                WHERE user_id IN (?, ?)
                """,
                (sender_id, receiver_id)
            ).fetchone()[0]

            if users != 2:
                raise ValueError(
                    "Sender or receiver does not exist."
                )

            # Verify that both users have added each other.
            contacts = connection.execute(
                """
                SELECT COUNT(*)
                FROM contacts
                WHERE
                    (user_id = ? AND contact_user_id = ?)
                    OR
                    (user_id = ? AND contact_user_id = ?)
                """,
                (
                    sender_id,
                    receiver_id,
                    receiver_id,
                    sender_id
                )
            ).fetchone()[0]

            if contacts != 2:
                raise ValueError(
                    "Users must be mutual contacts to exchange messages."
                )

        return True

    def save_message(
        self,
        sender_id,
        receiver_id,
        content,
        message_type="TEXT"
    ):

        # Validate message participants before database insertion.
        self.validate_message_participants(
            sender_id,
            receiver_id
        )

        # Validate message content.
        if not validate_message(content):
            raise ValueError("Invalid message content.")

        # Validate message type.
        if message_type not in ("TEXT", "IMAGE", "FILE"):
            raise ValueError("Unsupported message type.")

        # Insert the validated message.
        with self.get_connection() as connection:
            cursor = connection.execute(
                """
                INSERT INTO messages
                (sender_id, receiver_id, message_content, message_type)
                VALUES (?, ?, ?, ?)
                """,
                (
                    sender_id,
                    receiver_id,
                    content.strip(),
                    message_type
                )
            )

            return cursor.lastrowid

    def get_conversation(self, user_id, contact_user_id):
        with self.get_connection() as connection:
            messages = connection.execute(
                """
                SELECT *
                FROM messages
                WHERE (sender_id = ? AND receiver_id = ?)
                   OR (sender_id = ? AND receiver_id = ?)
                ORDER BY timestamp ASC
                """,
                (
                    user_id,
                    contact_user_id,
                    contact_user_id,
                    user_id
                )
            ).fetchall()

        return [dict(message) for message in messages]

    def update_delivery_status(self, message_id, status):
        allowed_statuses = ("SENT", "DELIVERED", "READ", "FAILED")

        if status not in allowed_statuses:
            raise ValueError("Invalid delivery status.")

        with self.get_connection() as connection:
            cursor = connection.execute(
                """
                UPDATE messages
                SET delivery_status = ?
                WHERE message_id = ?
                """,
                (status, message_id)
            )

            return cursor.rowcount > 0

    # ---------------- FILE TRANSFER MANAGEMENT ----------------

    def save_file_transfer(
        self,
        sender_id,
        receiver_id,
        filename,
        file_type,
        file_path,
        file_size
    ):
        if sender_id == receiver_id:
            raise ValueError("Sender and receiver cannot be the same.")

        if not validate_filename(filename):
            raise ValueError("Invalid filename.")

        if file_type not in ("IMAGE", "DOCUMENT"):
            raise ValueError("Unsupported file type.")

        if (
            not isinstance(file_size, int)
            or isinstance(file_size, bool)
            or file_size < 0
        ):
            raise ValueError("Invalid file size.")

        with self.get_connection() as connection:
            cursor = connection.execute(
                """
                INSERT INTO file_transfers
                (sender_id, receiver_id, filename, file_type,
                 file_path, file_size)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    sender_id,
                    receiver_id,
                    filename,
                    file_type,
                    str(file_path),
                    file_size
                )
            )

            return cursor.lastrowid

    def get_file_history(self, user_id, contact_user_id=None):
        with self.get_connection() as connection:

            if contact_user_id is None:
                files = connection.execute(
                    """
                    SELECT *
                    FROM file_transfers
                    WHERE sender_id = ? OR receiver_id = ?
                    ORDER BY timestamp DESC
                    """,
                    (user_id, user_id)
                ).fetchall()

            else:
                files = connection.execute(
                    """
                    SELECT *
                    FROM file_transfers
                    WHERE (sender_id = ? AND receiver_id = ?)
                       OR (sender_id = ? AND receiver_id = ?)
                    ORDER BY timestamp DESC
                    """,
                    (
                        user_id,
                        contact_user_id,
                        contact_user_id,
                        user_id
                    )
                ).fetchall()

        return [dict(file_record) for file_record in files]

    def update_file_status(self, file_id, status):
        allowed_statuses = ("SENT", "DELIVERED", "FAILED")

        if status not in allowed_statuses:
            raise ValueError("Invalid file transfer status.")

        with self.get_connection() as connection:
            cursor = connection.execute(
                """
                UPDATE file_transfers
                SET transfer_status = ?
                WHERE file_id = ?
                """,
                (status, file_id)
            )

            return cursor.rowcount > 0
