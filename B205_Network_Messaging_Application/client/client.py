
import logging
import socket
import threading
import base64

from pathlib import Path

from config import settings

from common.protocol import (
    encode_message,
    receive_message as receive_protocol_message
)

from common.message_types import (
    PING_MESSAGE,
    DISCONNECT_MESSAGE,
    REGISTER_MESSAGE,
    LOGIN_MESSAGE,
    TEXT_MESSAGE,
    MESSAGE_HISTORY,
    CONTACT_ADD,
    CONTACT_REMOVE,
    CONTACT_LIST,
    IMAGE_TRANSFER
)

from common.validators import validate_filename


# LOGGING CONFIGURATION

logger = logging.getLogger("B205.Client")


# TCP MESSAGING CLIENT

class MessagingClient:

    def __init__(self, host=None, port=None):

        self.host = host or "127.0.0.1"
        self.port = port or settings.SERVER_PORT

        self.client_socket = None
        self.connected = False

        # Authentication session information.
        self.authenticated = False
        self.user_id = None
        self.username = None

        self.send_lock = threading.Lock()

    # CONNECT TO SERVER

    def connect(self):

        if self.connected:
            return True

        try:

            self.client_socket = socket.socket(
                socket.AF_INET,
                socket.SOCK_STREAM
            )

            self.client_socket.settimeout(
                settings.SOCKET_TIMEOUT
            )

            self.client_socket.connect(
                (self.host, self.port)
            )

            self.connected = True

            logger.info(
                "Connected to server at %s:%s",
                self.host,
                self.port
            )

            return True

        except (OSError, socket.timeout) as error:

            logger.error(
                "Unable to connect to server: %s",
                error
            )

            self.close_connection()
            return False

    # SEND MESSAGE TO SERVER

    def send_message(self, message):

        if not self.connected or self.client_socket is None:

            logger.warning(
                "Cannot send message: client is disconnected."
            )

            return False

        try:

            encoded_message = encode_message(message)

            with self.send_lock:

                self.client_socket.sendall(
                    encoded_message
                )

            logger.info("Message sent to server.")

            return True

        except (OSError, ConnectionError, ValueError, TypeError) as error:

            logger.error(
                "Failed to send message: %s",
                error
            )

            if isinstance(error, (OSError, ConnectionError)):

                self.close_connection()

            return False

    # RECEIVE RESPONSE FROM SERVER

    def receive_response(self):

        if not self.connected or self.client_socket is None:

            logger.warning(
                "Cannot receive response: client is disconnected."
            )

            return None

        try:

            response = receive_protocol_message(
                self.client_socket
            )

            if response is None:

                self.close_connection()

                logger.info(
                    "Server closed the connection."
                )

                return None

            logger.info("Response received from server.")

            return response

        except socket.timeout:

            logger.warning(
                "Server response timed out."
            )

            return None

        except (OSError, ConnectionError) as error:

            logger.error(
                "Failed to receive response: %s",
                error
            )

            self.close_connection()
            return None

    # USER REGISTRATION

    def register(self, username, password):

        if not self.connected:

            return {
                "status": "error",
                "message": "Client is not connected to the server."
            }

        registration_message = {
            "type": REGISTER_MESSAGE,
            "username": username,
            "password": password
        }

        if not self.send_message(registration_message):
            return None

        response = self.receive_response()

        if response is None:
            return None

        if response.get("status") == "success":

            self.authenticated = True
            self.user_id = response.get("user_id")
            self.username = response.get("username", username)

            logger.info(
                "User registered successfully: %s",
                self.username
            )

        else:

            logger.warning(
                "Registration failed: %s",
                response.get("message", "Unknown error")
            )

        return response

    # USER LOGIN

    def login(self, username, password):

        if not self.connected:

            return {
                "status": "error",
                "message": "Client is not connected to the server."
            }

        login_message = {
            "type": LOGIN_MESSAGE,
            "username": username,
            "password": password
        }

        if not self.send_message(login_message):
            return None

        response = self.receive_response()

        if response is None:
            return None

        if response.get("status") == "success":

            self.authenticated = True
            self.user_id = response.get("user_id")
            self.username = response.get("username", username)

            logger.info(
                "User logged in successfully: %s",
                self.username
            )

        else:

            logger.warning(
                "Login failed: %s",
                response.get("message", "Invalid credentials")
            )

        return response

    # SEND PING REQUEST

    def ping_server(self):

        if not self.authenticated:

            logger.warning(
                "Authentication required before sending PING."
            )

            return False

        ping_message = {
            "type": PING_MESSAGE
        }

        return self.send_message(ping_message)

    # SEND PRIVATE TEXT MESSAGE

    def send_text_message(self, receiver_id, content):

        if not self.authenticated:

            logger.warning(
                "Authentication required before sending messages."
            )

            return False

        message = {
            "type": TEXT_MESSAGE,
            "receiver_id": receiver_id,
            "content": content
        }

        return self.send_message(message)

    # SEND IMAGE MESSAGE

    def send_image(self, receiver_id, image_path):

        if not self.authenticated:

            logger.warning(
                "Authentication required before sending images."
            )

            return False

        if not self.is_valid_user_id(receiver_id):

            logger.warning(
                "Invalid receiver ID supplied for image transfer."
            )

            return False

        max_image_size = 5 * 1024 * 1024

        image_path = Path(image_path)

        # Check whether the selected file exists.

        if not image_path.is_file():

            logger.warning(
                "Selected image file does not exist."
            )

            return False

        # Validate filename.

        filename = image_path.name

        if not validate_filename(filename):

            logger.warning(
                "Invalid image filename."
            )

            return False

        # Validate extension.

        allowed_extensions = {
            ".png",
            ".jpg",
            ".jpeg",
            ".gif",
            ".webp"
        }

        extension = image_path.suffix.lower()

        if extension not in allowed_extensions:

            logger.warning(
                "Unsupported image format: %s",
                extension
            )

            return False

        try:

            # Check file size before reading.

            file_size = image_path.stat().st_size

            if file_size <= 0 or file_size > max_image_size:

                logger.warning(
                    "Image must be between 1 byte and 5 MB."
                )

                return False

            # Read binary image data.

            with image_path.open("rb") as image_file:

                image_bytes = image_file.read(
                    max_image_size + 1
                )

            if not image_bytes or len(image_bytes) > max_image_size:

                logger.warning(
                    "Image exceeds the permitted size."
                )

                return False

            # Encode image data using Base64.

            encoded_image = base64.b64encode(
                image_bytes
            ).decode("ascii")

            # Prepare image-transfer request.

            image_message = {
                "type": IMAGE_TRANSFER,
                "receiver_id": receiver_id,
                "filename": filename,
                "image_data": encoded_image
            }

            # Send request without reading from the socket.
            # The GUI background receiver handles the response.

            result = self.send_message(image_message)

            if result:

                logger.info(
                    "Image transfer request sent: %s to user %s",
                    filename,
                    receiver_id
                )

            return result

        except OSError:

            logger.exception(
                "Unable to read the selected image."
            )

            return False

    # REQUEST PRIVATE CONVERSATION HISTORY

    def request_message_history(self, contact_user_id):

        if not self.authenticated:

            logger.warning(
                "Authentication required before requesting message history."
            )

            return False

        if not self.is_valid_user_id(contact_user_id):

            logger.warning(
                "Invalid contact user ID supplied for message history."
            )

            return False

        history_request = {
            "type": MESSAGE_HISTORY,
            "contact_user_id": contact_user_id
        }

        logger.info(
            "Requesting conversation history with user ID %s.",
            contact_user_id
        )

        return self.send_message(history_request)

    # VALIDATE USER ID

    @staticmethod
    def is_valid_user_id(user_id):

        return (
            isinstance(user_id, int)
            and not isinstance(user_id, bool)
            and user_id > 0
        )

    # ADD CONTACT

    def add_contact(self, contact_user_id):

        if not self.authenticated:

            logger.warning(
                "Authentication required before adding contacts."
            )

            return False

        if not self.is_valid_user_id(contact_user_id):

            logger.warning(
                "Invalid contact user ID supplied."
            )

            return False

        contact_request = {
            "type": CONTACT_ADD,
            "contact_user_id": contact_user_id
        }

        logger.info(
            "Sending contact-add request for user ID %s.",
            contact_user_id
        )

        return self.send_message(contact_request)

    # REMOVE CONTACT

    def remove_contact(self, contact_user_id):

        if not self.authenticated:

            logger.warning(
                "Authentication required before removing contacts."
            )

            return False

        if not self.is_valid_user_id(contact_user_id):

            logger.warning(
                "Invalid contact user ID supplied."
            )

            return False

        contact_request = {
            "type": CONTACT_REMOVE,
            "contact_user_id": contact_user_id
        }

        logger.info(
            "Sending contact-removal request for user ID %s.",
            contact_user_id
        )

        return self.send_message(contact_request)

    # REQUEST CONTACT LIST

    def request_contact_list(self):

        if not self.authenticated:

            logger.warning(
                "Authentication required before requesting contacts."
            )

            return False

        contact_request = {
            "type": CONTACT_LIST
        }

        logger.info(
            "Requesting contact list from server."
        )

        return self.send_message(contact_request)

    # CLOSE CLIENT CONNECTION

    def close_connection(self):

        self.connected = False
        self.authenticated = False
        self.user_id = None
        self.username = None

        if self.client_socket is not None:

            try:

                self.client_socket.shutdown(
                    socket.SHUT_RDWR
                )

            except OSError:
                pass

            try:

                self.client_socket.close()

            except OSError:
                pass

            self.client_socket = None

        logger.info("Client connection closed.")

    # DISCONNECT FROM SERVER

    def disconnect(self):

        if self.connected:

            disconnect_message = {
                "type": DISCONNECT_MESSAGE
            }

            self.send_message(disconnect_message)

        self.close_connection()


# APPLICATION ENTRY POINT

if __name__ == "__main__":

    logging.basicConfig(
        level=getattr(logging, settings.LOG_LEVEL),
        format=settings.LOG_FORMAT
    )

    client = MessagingClient()

    if client.connect():

        print("Successfully connected to the messaging server.")

        username = input("Enter username: ")
        password = input("Enter password: ")

        response = client.login(
            username,
            password
        )

        if response and response.get("status") == "success":

            print("Login successful.")

            if client.ping_server():

                ping_response = client.receive_response()

                if ping_response:
                    print("Server response:", ping_response)

        else:

            print("Authentication failed:", response)

        client.disconnect()

        print("Client disconnected successfully.")

    else:

        print("Unable to connect to the messaging server.")
