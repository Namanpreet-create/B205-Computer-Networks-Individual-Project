import os
import hashlib
import hmac


# Password hashing configuration
HASH_ALGORITHM = "sha256"
ITERATIONS = 600000
SALT_SIZE = 16


def hash_password(password):
    """
    Generate a secure salted password hash.

    A unique random salt is generated for each password.
    The salt and hash are stored together.
    """

    if not isinstance(password, str) or not password:
        raise ValueError("A valid password is required.")

    salt = os.urandom(SALT_SIZE)

    password_hash = hashlib.pbkdf2_hmac(
        HASH_ALGORITHM,
        password.encode("utf-8"),
        salt,
        ITERATIONS
    )

    return (
        f"pbkdf2_{HASH_ALGORITHM}$"
        f"{ITERATIONS}$"
        f"{salt.hex()}$"
        f"{password_hash.hex()}"
    )


def verify_password(password, stored_hash):
    """
    Verify a password against its stored salted hash.

    Returns True if the password matches.
    Otherwise, returns False.
    """

    if not isinstance(password, str):
        return False

    if not isinstance(stored_hash, str):
        return False

    try:
        algorithm, iterations, salt_hex, hash_hex = (
            stored_hash.split("$")
        )

        if algorithm != f"pbkdf2_{HASH_ALGORITHM}":
            return False

        iterations = int(iterations)

        if not 100000 <= iterations <= 2000000:
            return False

        salt = bytes.fromhex(salt_hex)
        expected_hash = bytes.fromhex(hash_hex)

        if len(salt) != SALT_SIZE or len(expected_hash) != 32:
            return False

        calculated_hash = hashlib.pbkdf2_hmac(
            HASH_ALGORITHM,
            password.encode("utf-8"),
            salt,
            iterations
        )

        return hmac.compare_digest(
            calculated_hash,
            expected_hash
        )

    except (ValueError, TypeError):
        return False
