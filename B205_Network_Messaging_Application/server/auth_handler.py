
import logging
import sqlite3

from database.models import DatabaseModels
from common.message_types import (
    REGISTER_MESSAGE,
    LOGIN_MESSAGE,
    ERROR_MESSAGE
)



# LOGGING CONFIGURATION


logger = logging.getLogger("B205.AuthHandler")



# AUTHENTICATION HANDLER


class AuthHandler:

    def __init__(self, database_models=None):

        self.database = database_models or DatabaseModels()


    # USER REGISTRATION


    def register_user(self, message):

        username = message.get("username")
        password = message.get("password")

        try:

            if not username or not password:
                raise ValueError(
                    "Username and password are required."
                )

            user_id = self.database.register_user(
                username,
                password
            )

            logger.info(
                "New user registered: %s",
                username
            )

            return {
                "type": REGISTER_MESSAGE,
                "status": "success",
                "message": "Registration successful.",
                "user_id": user_id,
                "username": username
            }

        except (ValueError, sqlite3.IntegrityError) as error:

            logger.warning(
                "Registration failed for %s: %s",
                username,
                error
            )

            return {
                "type": ERROR_MESSAGE,
                "status": "error",
                "message": str(error)
            }

        except Exception:

            logger.exception(
                "Unexpected registration error."
            )

            return {
                "type": ERROR_MESSAGE,
                "status": "error",
                "message": "Registration could not be completed."
            }


    # USER LOGIN


    def login_user(self, message):

        username = message.get("username")
        password = message.get("password")

        try:

            if not username or not password:
                raise ValueError(
                    "Username and password are required."
                )

            user = self.database.authenticate_user(
                username,
                password
            )

            if user is None:

                logger.warning(
                    "Failed login attempt for username: %s",
                    username
                )

                return {
                    "type": ERROR_MESSAGE,
                    "status": "error",
                    "message": "Invalid username or password."
                }

            logger.info(
                "User logged in successfully: %s",
                username
            )

            return {
                "type": LOGIN_MESSAGE,
                "status": "success",
                "message": "Login successful.",
                "user_id": user["user_id"],
                "username": user["username"]
            }

        except ValueError as error:

            return {
                "type": ERROR_MESSAGE,
                "status": "error",
                "message": str(error)
            }

        except Exception:

            logger.exception(
                "Unexpected login error."
            )

            return {
                "type": ERROR_MESSAGE,
                "status": "error",
                "message": "Login could not be completed."
            }

    # PROCESS AUTHENTICATION REQUEST


    def handle_authentication(self, message):

        message_type = message.get("type")

        if message_type == REGISTER_MESSAGE:

            return self.register_user(message)

        elif message_type == LOGIN_MESSAGE:

            return self.login_user(message)

        else:

            return {
                "type": ERROR_MESSAGE,
                "status": "error",
                "message": "Unsupported authentication request."
            }
