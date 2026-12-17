import re
from pathlib import PurePath


# Maximum permitted input lengths
MAX_USERNAME_LENGTH = 30
MAX_PASSWORD_LENGTH = 128
MAX_MESSAGE_LENGTH = 5000
MAX_FILENAME_LENGTH = 255


def validate_username(username):
    """
    Validate a username.

    Usernames must:
    - Contain between 3 and 30 characters.
    - Start with a letter.
    - Contain only letters, numbers and underscores.
    """

    if not isinstance(username, str):
        return False

    username = username.strip()

    if not 3 <= len(username) <= MAX_USERNAME_LENGTH:
        return False

    pattern = r"^[A-Za-z][A-Za-z0-9_]*$"

    return re.fullmatch(pattern, username) is not None


def validate_password(password):
    """
    Validate password length.

    Password complexity is checked during registration.
    """

    if not isinstance(password, str):
        return False

    return 8 <= len(password) <= MAX_PASSWORD_LENGTH


def validate_message(message):
    """
    Validate a text message.

    Empty messages and messages exceeding the
    permitted length are rejected.
    """

    if not isinstance(message, str):
        return False

    message = message.strip()

    return 1 <= len(message) <= MAX_MESSAGE_LENGTH


def validate_filename(filename):
    """
    Validate uploaded filenames.

    Rejects path traversal attempts and unsafe names.
    """

    if not isinstance(filename, str):
        return False

    if not filename or len(filename) > MAX_FILENAME_LENGTH:
        return False

    if filename in (".", ".."):
        return False

    if "/" in filename or "\\" in filename:
        return False

    if PurePath(filename).name != filename:
        return False

    if any(ord(character) < 32 for character in filename):
        return False

    return re.fullmatch(
        r"[A-Za-z0-9_. -]+",
        filename
    ) is not None
