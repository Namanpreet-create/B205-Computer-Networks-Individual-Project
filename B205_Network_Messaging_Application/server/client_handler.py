
import logging
import socket
import threading
import base64
import binascii
import uuid

from pathlib import Path

from common.protocol import receive_message, encode_message

from common.message_types import (
    PING_MESSAGE,
    PONG_MESSAGE,
    DISCONNECT_MESSAGE,
    ERROR_MESSAGE,
    REGISTER_MESSAGE,
    LOGIN_MESSAGE,
    TEXT_MESSAGE,
    DELIVERY_STATUS,
    MESSAGE_HISTORY,
    CONTACT_ADD,
    CONTACT_REMOVE,
    CONTACT_LIST,
    IMAGE_TRANSFER,
    IMAGE_TRANSFER_RESULT
)

from common.validators import validate_filename

from server.auth_handler import AuthHandler


logger = logging.getLogger("B205.ClientHandler")


class ClientHandler(threading.Thread):

    def __init__(
        self,
        client_socket,
        client_address,
        server=None,
        database_models=None
    ):
        super().__init__(daemon=True)

        self.client_socket = client_socket
        self.client_address = client_address
        self.server = server
        self.running = True

        self.authenticated = False
        self.user_id = None
        self.username = None

        self.send_lock = threading.Lock()

        self.auth_handler = AuthHandler(
            database_models=database_models
        )

        self.database = self.auth_handler.database

    # SEND RESPONSE

    def send_response(self, response):

        try:

            encoded_response = encode_message(response)

            with self.send_lock:

                if not self.running:
                    return False

                self.client_socket.sendall(encoded_response)

            return True

        except (OSError, ConnectionError):

            logger.exception(
                "Failed to send response to %s",
                self.client_address
            )

            return False

    # AUTHENTICATION

    def handle_authentication(self, message):

        if self.authenticated:

            self.send_error(
                "Client is already authenticated."
            )

            return

        response = self.auth_handler.handle_authentication(
            message
        )

        if response.get("status") == "success":

            self.user_id = response.get("user_id")
            self.username = response.get("username")

            self.authenticated = True

            if self.server is not None:

                registered = self.server.register_online_client(
                    self
                )

                if not registered:

                    self.authenticated = False
                    self.user_id = None
                    self.username = None

                    self.send_error(
                        "This account is already connected "
                        "from another client."
                    )

                    return

            logger.info(
                "User authenticated: %s (ID: %s)",
                self.username,
                self.user_id
            )

        self.send_response(response)

    # AUTHENTICATION CHECK

    def require_authentication(self):

        if not self.authenticated:

            self.send_error(
                "Authentication required. Please log in first."
            )

            return False

        return True

    # ERROR RESPONSE

    def send_error(self, error_message):

        self.send_response({
            "type": ERROR_MESSAGE,
            "status": "error",
            "message": error_message
        })

    # VALIDATE USER ID

    @staticmethod
    def is_valid_user_id(user_id):

        return (
            isinstance(user_id, int)
            and not isinstance(user_id, bool)
            and user_id > 0
        )

    # ADD CONTACT

    def handle_contact_add(self, message):

        if not self.require_authentication():
            return

        contact_user_id = message.get("contact_user_id")

        if not self.is_valid_user_id(contact_user_id):

            self.send_error(
                "A valid contact user ID is required."
            )

            return

        try:

            self.database.add_contact(
                self.user_id,
                contact_user_id
            )

            contact = self.database.get_user_by_id(
                contact_user_id
            )

            self.send_response({
                "type": CONTACT_ADD,
                "status": "success",
                "contact": contact,
                "message": "Contact added successfully."
            })

            logger.info(
                "Contact added: user=%s contact=%s",
                self.user_id,
                contact_user_id
            )

        except ValueError as error:

            self.send_error(str(error))

        except Exception:

            logger.exception(
                "Failed to add contact for user %s",
                self.user_id
            )

            self.send_error(
                "Unable to add contact."
            )

    # REMOVE CONTACT

    def handle_contact_remove(self, message):

        if not self.require_authentication():
            return

        contact_user_id = message.get("contact_user_id")

        if not self.is_valid_user_id(contact_user_id):

            self.send_error(
                "A valid contact user ID is required."
            )

            return

        if contact_user_id == self.user_id:

            self.send_error(
                "You cannot remove yourself as a contact."
            )

            return

        try:

            self.database.remove_contact(
                self.user_id,
                contact_user_id
            )

            self.send_response({
                "type": CONTACT_REMOVE,
                "status": "success",
                "contact_user_id": contact_user_id,
                "message": "Contact removal request processed."
            })

            logger.info(
                "Contact removed: user=%s contact=%s",
                self.user_id,
                contact_user_id
            )

        except Exception:

            logger.exception(
                "Failed to remove contact for user %s",
                self.user_id
            )

            self.send_error(
                "Unable to remove contact."
            )

    # RETRIEVE CONTACT LIST

    def handle_contact_list(self):

        if not self.require_authentication():
            return

        try:

            contacts = self.database.get_contacts(
                self.user_id
            )

            self.send_response({
                "type": CONTACT_LIST,
                "status": "success",
                "contacts": contacts,
                "message": "Contact list retrieved successfully."
            })

            logger.info(
                "Contact list retrieved: user=%s contacts=%s",
                self.user_id,
                len(contacts)
            )

        except Exception:

            logger.exception(
                "Failed to retrieve contacts for user %s",
                self.user_id
            )

            self.send_error(
                "Unable to retrieve contact list."
            )

    # PRIVATE TEXT MESSAGE

    def handle_text_message(self, message):

        if not self.require_authentication():
            return

        recipient_id = message.get("receiver_id")
        content = message.get("content")

        if not self.is_valid_user_id(recipient_id):

            self.send_error(
                "A valid receiver ID is required."
            )

            return

        sender_id = self.user_id

        try:

            message_id = self.database.save_message(
                sender_id=sender_id,
                receiver_id=recipient_id,
                content=content,
                message_type="TEXT"
            )

        except ValueError as error:

            self.send_error(str(error))
            return

        except Exception:

            logger.exception(
                "Failed to save message from user %s",
                sender_id
            )

            self.send_error(
                "The message could not be saved."
            )

            return

        recipient_message = {
            "type": TEXT_MESSAGE,
            "status": "success",
            "message_id": message_id,
            "sender_id": sender_id,
            "sender_username": self.username,
            "receiver_id": recipient_id,
            "content": content.strip(),
            "message_type": "TEXT"
        }

        recipient_handler = None

        if self.server is not None:

            recipient_handler = self.server.get_online_client(
                recipient_id
            )

        delivered = False

        if recipient_handler is not None:

            delivered = recipient_handler.send_response(
                recipient_message
            )

        if delivered:

            self.database.update_delivery_status(
                message_id,
                "DELIVERED"
            )

            delivery_status = "DELIVERED"

        else:

            delivery_status = "SENT"

        self.send_response({
            "type": DELIVERY_STATUS,
            "status": "success",
            "message_id": message_id,
            "delivery_status": delivery_status,
            "message": (
                "Message delivered successfully."
                if delivered
                else "Message saved. Recipient is currently offline."
            )
        })

        logger.info(
            "Message %s: sender=%s recipient=%s status=%s",
            message_id,
            sender_id,
            recipient_id,
            delivery_status
        )

    # IMAGE TRANSFER

    def handle_image_transfer(self, message):

        if not self.require_authentication():
            return

        sender_id = self.user_id
        receiver_id = message.get("receiver_id")
        filename = message.get("filename")
        image_data = message.get("image_data")

        max_image_size = 5 * 1024 * 1024

        def send_transfer_result(status, message_text, **extra):

            response = {
                "type": IMAGE_TRANSFER_RESULT,
                "status": status,
                "message": message_text,
                **extra
            }

            self.send_response(response)

        # Validate recipient.

        if not self.is_valid_user_id(receiver_id):

            send_transfer_result(
                "error",
                "A valid recipient user ID is required."
            )

            return

        if receiver_id == sender_id:

            send_transfer_result(
                "error",
                "You cannot send an image to yourself."
            )

            return

        # Validate filename.

        if not isinstance(filename, str) or not validate_filename(filename):

            send_transfer_result(
                "error",
                "Invalid image filename."
            )

            return

        extension = Path(filename).suffix.lower()

        allowed_extensions = {
            ".png",
            ".jpg",
            ".jpeg",
            ".gif",
            ".webp"
        }

        if extension not in allowed_extensions:

            send_transfer_result(
                "error",
                "Only PNG, JPG, JPEG, GIF and WEBP images are supported."
            )

            return

        # Validate Base64 image data.

        if not isinstance(image_data, str):

            send_transfer_result(
                "error",
                "Invalid image data."
            )

            return

        maximum_encoded_size = (
            (max_image_size + 2) // 3
        ) * 4

        if len(image_data) > maximum_encoded_size:

            send_transfer_result(
                "error",
                "Image exceeds the 5 MB size limit."
            )

            return

        try:

            image_bytes = base64.b64decode(
                image_data,
                validate=True
            )

        except (binascii.Error, ValueError):

            send_transfer_result(
                "error",
                "Image data could not be decoded."
            )

            return

        if not image_bytes or len(image_bytes) > max_image_size:

            send_transfer_result(
                "error",
                "Image must be between 1 byte and 5 MB."
            )

            return

        # Verify image signature.

        signatures = {

            ".png": lambda data: data.startswith(
                b"\x89PNG\r\n\x1a\n"
            ),

            ".jpg": lambda data: data.startswith(
                b"\xff\xd8\xff"
            ),

            ".jpeg": lambda data: data.startswith(
                b"\xff\xd8\xff"
            ),

            ".gif": lambda data: data.startswith(
                (b"GIF87a", b"GIF89a")
            ),

            ".webp": lambda data: (
                len(data) >= 12
                and data.startswith(b"RIFF")
                and data[8:12] == b"WEBP"
            )
        }

        if not signatures[extension](image_bytes):

            send_transfer_result(
                "error",
                "The image content does not match its file extension."
            )

            return

        # Validate mutual contact relationship.

        try:

            self.database.validate_message_participants(
                sender_id,
                receiver_id
            )

        except ValueError as error:

            send_transfer_result(
                "error",
                str(error)
            )

            return

        except Exception:

            logger.exception(
                "Image participant validation failed."
            )

            send_transfer_result(
                "error",
                "Unable to validate image-transfer participants."
            )

            return

        # Create storage directory.

        upload_directory = (
            Path(__file__).resolve().parent.parent
            / "uploads"
            / "images"
        )

        unique_filename = (
            f"{uuid.uuid4().hex}{extension}"
        )

        image_path = upload_directory / unique_filename

        try:

            upload_directory.mkdir(
                parents=True,
                exist_ok=True
            )

            # Save image to server.

            with open(image_path, "xb") as image_file:

                image_file.write(image_bytes)

            # Store transfer metadata.

            file_id = self.database.save_file_transfer(
                sender_id=sender_id,
                receiver_id=receiver_id,
                filename=filename,
                file_type="IMAGE",
                file_path=str(image_path),
                file_size=len(image_bytes)
            )

        except Exception:

            logger.exception(
                "Image storage or database recording failed."
            )

            try:

                if image_path.exists():
                    image_path.unlink()

            except OSError:

                logger.exception(
                    "Could not remove incomplete image file."
                )

            send_transfer_result(
                "error",
                "The image could not be stored."
            )

            return

        # Notify online recipient.

        recipient_handler = None

        if self.server is not None:

            recipient_handler = self.server.get_online_client(
                receiver_id
            )

        delivered = False

        if recipient_handler is not None:

            recipient_notification = {
                "type": IMAGE_TRANSFER,
                "status": "success",
                "file_id": file_id,
                "sender_id": sender_id,
                "sender_username": self.username,
                "receiver_id": receiver_id,
                "filename": filename,
                "file_size": len(image_bytes),
                "image_data": image_data
            }

            delivered = recipient_handler.send_response(
                recipient_notification
            )

        transfer_status = (
            "DELIVERED" if delivered else "SENT"
        )

        try:

            self.database.update_file_status(
                file_id,
                transfer_status
            )

        except Exception:

            logger.exception(
                "Could not update image transfer status."
            )

        send_transfer_result(
            "success",
            (
                "Image delivered successfully."
                if delivered
                else "Image saved. Recipient is currently offline."
            ),
            file_id=file_id,
            receiver_id=receiver_id,
            filename=filename,
            transfer_status=transfer_status
        )

        logger.info(
            "Image transfer completed: file=%s sender=%s "
            "receiver=%s status=%s",
            file_id,
            sender_id,
            receiver_id,
            transfer_status
        )

    # CONVERSATION HISTORY

    def handle_message_history(self, message):

        if not self.require_authentication():
            return

        contact_user_id = message.get("contact_user_id")

        if not self.is_valid_user_id(contact_user_id):

            self.send_error(
                "A valid contact user ID is required."
            )

            return

        if contact_user_id == self.user_id:

            self.send_error(
                "You cannot retrieve a conversation with yourself."
            )

            return

        try:

            self.database.validate_message_participants(
                self.user_id,
                contact_user_id
            )

            conversation = self.database.get_conversation(
                self.user_id,
                contact_user_id
            )

            messages = [
                dict(row)
                for row in conversation
            ]

            self.send_response({
                "type": MESSAGE_HISTORY,
                "status": "success",
                "contact_user_id": contact_user_id,
                "messages": messages,
                "message": (
                    "Conversation history retrieved successfully."
                )
            })

            logger.info(
                "History retrieved: user=%s contact=%s messages=%s",
                self.user_id,
                contact_user_id,
                len(messages)
            )

        except ValueError as error:

            self.send_error(str(error))

        except Exception:

            logger.exception(
                "Failed to retrieve conversation history."
            )

            self.send_error(
                "Unable to retrieve conversation history."
            )

    # PROCESS INCOMING MESSAGE

    def handle_message(self, message):

        if not isinstance(message, dict):

            self.send_error(
                "Invalid message format."
            )

            return

        message_type = message.get("type")

        logger.info(
            "Received message type: %r from %s",
            message_type,
            self.client_address
        )

        # Registration

        if message_type == REGISTER_MESSAGE:

            self.handle_authentication(message)

        # Login

        elif message_type == LOGIN_MESSAGE:

            self.handle_authentication(message)

        # Disconnect

        elif message_type == DISCONNECT_MESSAGE:

            logger.info(
                "Client requested disconnection: %s",
                self.client_address
            )

            self.running = False

        # Remaining requests require authentication.

        elif not self.require_authentication():

            return

        # Ping

        elif message_type == PING_MESSAGE:

            self.send_response({
                "type": PONG_MESSAGE,
                "status": "success",
                "message": "Server is active."
            })

        # Private text message

        elif message_type == TEXT_MESSAGE:

            self.handle_text_message(message)

        # Image transfer

        elif message_type == IMAGE_TRANSFER:

            self.handle_image_transfer(message)

        # Conversation history

        elif message_type in (
            MESSAGE_HISTORY,
            "MESSAGE_HISTORY",
            "GET_MESSAGE_HISTORY"
        ):

            self.handle_message_history(message)

        # Add contact

        elif message_type == CONTACT_ADD:

            self.handle_contact_add(message)

        # Remove contact

        elif message_type == CONTACT_REMOVE:

            self.handle_contact_remove(message)

        # Retrieve contacts

        elif message_type == CONTACT_LIST:

            self.handle_contact_list()

        # Unsupported request

        else:

            logger.warning(
                "Unsupported message type received: %r",
                message_type
            )

            self.send_error(
                f"Unsupported message type: {message_type}"
            )

    # CLIENT CONNECTION LOOP

    def run(self):

        logger.info(
            "Client connected: %s",
            self.client_address
        )

        try:

            while self.running:

                message = receive_message(
                    self.client_socket
                )

                if message is None:
                    break

                self.handle_message(message)

        except (ConnectionError, OSError):

            logger.exception(
                "Connection error with %s",
                self.client_address
            )

        except Exception:

            logger.exception(
                "Unexpected error handling client %s",
                self.client_address
            )

        finally:

            self.close_connection()

    # CLOSE CONNECTION

    def close_connection(self):

        self.running = False

        if self.server is not None:

            self.server.unregister_online_client(self)

            with self.server.lock:

                if self in self.server.client_handlers:

                    self.server.client_handlers.remove(self)

        try:

            self.client_socket.shutdown(socket.SHUT_RDWR)

        except OSError:
            pass

        try:

            self.client_socket.close()

        except OSError:
            pass

        logger.info(
            "Client connection closed: %s",
            self.client_address
        )
