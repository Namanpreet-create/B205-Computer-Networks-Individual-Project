
import sqlite3
from pathlib import Path


class Database:

    def __init__(self, database_path=None):

        if database_path is None:
            database_path = (
                Path(__file__).resolve().parent
                / "messaging.db"
            )

        self.database_path = Path(database_path)

        # Create the database directory if it does not exist.
        self.database_path.parent.mkdir(
            parents=True,
            exist_ok=True
        )

    # DATABASE CONNECTION

    def get_connection(self):

        connection = sqlite3.connect(
            str(self.database_path),
            timeout=30
        )

        connection.row_factory = sqlite3.Row

        # Enable foreign-key constraints.
        connection.execute(
            "PRAGMA foreign_keys = ON"
        )

        return connection

    # DATABASE INITIALISATION


    def initialise_database(self):

        connection = self.get_connection()

        try:

            connection.executescript(
                """
                CREATE TABLE IF NOT EXISTS users (

                    user_id INTEGER PRIMARY KEY AUTOINCREMENT,

                    username TEXT NOT NULL UNIQUE,

                    password_hash TEXT NOT NULL,

                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );


                CREATE TABLE IF NOT EXISTS contacts (

                    contact_id INTEGER PRIMARY KEY AUTOINCREMENT,

                    user_id INTEGER NOT NULL,

                    contact_user_id INTEGER NOT NULL,

                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

                    FOREIGN KEY (user_id)
                        REFERENCES users(user_id)
                        ON DELETE CASCADE,

                    FOREIGN KEY (contact_user_id)
                        REFERENCES users(user_id)
                        ON DELETE CASCADE,

                    UNIQUE (user_id, contact_user_id),

                    CHECK (user_id != contact_user_id)
                );


                CREATE TABLE IF NOT EXISTS messages (

                    message_id INTEGER PRIMARY KEY AUTOINCREMENT,

                    sender_id INTEGER NOT NULL,

                    receiver_id INTEGER NOT NULL,

                    message_content TEXT NOT NULL,

                    message_type TEXT NOT NULL DEFAULT 'TEXT',

                    delivery_status TEXT NOT NULL DEFAULT 'SENT',

                    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

                    FOREIGN KEY (sender_id)
                        REFERENCES users(user_id),

                    FOREIGN KEY (receiver_id)
                        REFERENCES users(user_id),

                    CHECK (sender_id != receiver_id),

                    CHECK (
                        message_type IN ('TEXT', 'IMAGE', 'FILE')
                    ),

                    CHECK (
                        delivery_status IN (
                            'SENT',
                            'DELIVERED',
                            'READ',
                            'FAILED'
                        )
                    )
                );


                CREATE TABLE IF NOT EXISTS file_transfers (

                    file_id INTEGER PRIMARY KEY AUTOINCREMENT,

                    sender_id INTEGER NOT NULL,

                    receiver_id INTEGER NOT NULL,

                    filename TEXT NOT NULL,

                    file_type TEXT NOT NULL,

                    file_path TEXT NOT NULL,

                    file_size INTEGER NOT NULL,

                    transfer_status TEXT NOT NULL DEFAULT 'SENT',

                    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

                    FOREIGN KEY (sender_id)
                        REFERENCES users(user_id),

                    FOREIGN KEY (receiver_id)
                        REFERENCES users(user_id),

                    CHECK (sender_id != receiver_id),

                    CHECK (
                        file_type IN ('IMAGE', 'DOCUMENT')
                    ),

                    CHECK (file_size >= 0),

                    CHECK (
                        transfer_status IN (
                            'SENT',
                            'DELIVERED',
                            'FAILED'
                        )
                    )
                );


                CREATE INDEX IF NOT EXISTS idx_messages_sender_receiver
                ON messages(sender_id, receiver_id);


                CREATE INDEX IF NOT EXISTS idx_messages_receiver
                ON messages(receiver_id);


                CREATE INDEX IF NOT EXISTS idx_file_transfers_sender_receiver
                ON file_transfers(sender_id, receiver_id);


                CREATE INDEX IF NOT EXISTS idx_contacts_user
                ON contacts(user_id);
                """
            )

            connection.commit()

        except Exception:

            connection.rollback()

            raise

        finally:

            connection.close()


    # CLOSE CONNECTION


    def close_connection(self, connection):

        if connection is not None:
            connection.close()



# DIRECT EXECUTION TEST


if __name__ == "__main__":

    database = Database()

    database.initialise_database()

    print("Database initialised successfully.")

    print(
        f"Database location: {database.database_path}"
    )
