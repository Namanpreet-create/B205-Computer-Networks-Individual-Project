
"""
Module: test_common.py

Purpose:
Tests the validation and password security modules.
"""

import sys
from pathlib import Path

# Add the project root to the Python import path
PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from common.validators import (
    validate_username,
    validate_password,
    validate_message,
    validate_filename
)

from common.security import (
    hash_password,
    verify_password
)


def run_tests():

    print("\n--- VALIDATION TESTS ---")

    assert validate_username("User_123")
    assert not validate_username("12User")

    assert validate_password("Password123")
    assert not validate_password("short")

    assert validate_message("Hello there!")
    assert not validate_message("   ")

    assert validate_filename("photo.jpg")
    assert not validate_filename("../secret.txt")

    print("All validation tests passed.")

    print("\n--- SECURITY TESTS ---")

    password = "SecurePassword123"

    stored_hash = hash_password(password)

    assert stored_hash != password

    assert verify_password(password, stored_hash)

    assert not verify_password(
        "IncorrectPassword",
        stored_hash
    )

    print("Password hashing test passed.")
    print("Password verification test passed.")

    print("\nAll common module tests completed successfully.")


if __name__ == "__main__":
    run_tests()
