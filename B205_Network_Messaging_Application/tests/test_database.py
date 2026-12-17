
import unittest
import tempfile
from pathlib import Path

from database.database import Database


class TestDatabase(unittest.TestCase):

    def setUp(self):
        """
        Create a temporary database for each test.
        This prevents tests from modifying the main database.
        """
        self.temp_directory = tempfile.TemporaryDirectory()

        self.database_path = (
            Path(self.temp_directory.name) / "test_messaging.db"
        )

        self.database = Database(
            database_path=self.database_path
        )

    def tearDown(self):
        """
        Clean up the temporary database after each test.
        """
        self.temp_directory.cleanup()

    def test_database_initialisation(self):
        """
        Verify that the database initialises successfully.
        """
        self.database.initialise_database()

        self.assertTrue(
            self.database_path.exists(),
            "Database file was not created."
        )

    def test_database_tables_creation(self):
        """
        Verify that all required database tables are created.
        """
        self.database.initialise_database()

        connection = self.database.get_connection()

        try:
            cursor = connection.cursor()

            cursor.execute(
                """
                SELECT name
                FROM sqlite_master
                WHERE type = 'table'
                AND name NOT LIKE 'sqlite_%'
                ORDER BY name
                """
            )

            tables = [
                row["name"]
                for row in cursor.fetchall()
            ]

            expected_tables = [
                "users",
                "contacts",
                "messages",
                "file_transfers"
            ]

            for table in expected_tables:
                with self.subTest(table=table):
                    self.assertIn(
                        table,
                        tables,
                        f"{table} table was not created."
                    )

        finally:
            self.database.close_connection(connection)

    def test_database_connection(self):
        """
        Verify that a database connection can be established.
        """
        self.database.initialise_database()

        connection = self.database.get_connection()

        try:
            self.assertIsNotNone(connection)

            cursor = connection.execute(
                "SELECT 1"
            )

            result = cursor.fetchone()

            self.assertEqual(result[0], 1)

        finally:
            self.database.close_connection(connection)

    def test_foreign_keys_enabled(self):
        """
        Verify that SQLite foreign-key enforcement is enabled.
        """
        connection = self.database.get_connection()

        try:
            result = connection.execute(
                "PRAGMA foreign_keys"
            ).fetchone()

            self.assertEqual(result[0], 1)

        finally:
            self.database.close_connection(connection)


if __name__ == "__main__":
    unittest.main(verbosity=2)
