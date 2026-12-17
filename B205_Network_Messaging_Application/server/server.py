
import logging
import socket
import threading

from config import settings
from database.models import DatabaseModels
from server.client_handler import ClientHandler



# LOGGING CONFIGURATION

logger = logging.getLogger("B205.Server")


# TCP SERVER CLASS


class MessagingServer:

    def __init__(self):

        self.host = settings.SERVER_HOST
        self.port = settings.SERVER_PORT

        self.server_socket = None
        self.running = False

        # Store all active client connections.
        self.client_handlers = []

        # Store authenticated clients using their user IDs.
        # Example: {1: ClientHandler, 2: ClientHandler}
        self.online_clients = {}

        # Thread-safe access to client collections.
        self.lock = threading.RLock()

        # Shared database models for all client handlers.
        self.database = DatabaseModels()


    # REGISTER ONLINE CLIENT

    def register_online_client(self, client_handler):

        if not client_handler.authenticated:
            return False

        user_id = client_handler.user_id

        if user_id is None:
            return False

        with self.lock:

            existing_handler = self.online_clients.get(user_id)

            # Prevent duplicate simultaneous logins.
            if (
                existing_handler is not None
                and existing_handler is not client_handler
                and existing_handler.running
            ):
                return False

            self.online_clients[user_id] = client_handler

            logger.info(
                "User %s registered as online.",
                client_handler.username
            )

        return True


    # REMOVE ONLINE CLIENT

    def unregister_online_client(self, client_handler):

        user_id = client_handler.user_id

        if user_id is None:
            return

        with self.lock:

            # Remove only if the registry still points
            # to this exact connection handler.
            if self.online_clients.get(user_id) is client_handler:

                del self.online_clients[user_id]

                logger.info(
                    "User %s removed from online registry.",
                    client_handler.username
                )


    # GET ONLINE CLIENT


    def get_online_client(self, user_id):

        with self.lock:

            handler = self.online_clients.get(user_id)

            if handler is not None and handler.running:
                return handler

        return None

    # START SERVER
    #

    def start(self):

        try:

            self.server_socket = socket.socket(
                socket.AF_INET,
                socket.SOCK_STREAM
            )

            self.server_socket.setsockopt(
                socket.SOL_SOCKET,
                socket.SO_REUSEADDR,
                1
            )

            self.server_socket.bind(
                (self.host, self.port)
            )

            self.server_socket.listen(
                settings.SERVER_BACKLOG
            )

            self.server_socket.settimeout(1.0)

            self.running = True

            logger.info(
                "Messaging server started on %s:%s",
                self.host,
                self.port
            )

            print(
                f"Messaging server listening on "
                f"{self.host}:{self.port}"
            )

            self.accept_connections()

        except OSError:

            logger.exception(
                "Failed to start messaging server."
            )

            raise

        finally:

            self.stop()


    # ACCEPT CLIENT CONNECTIONS

    def accept_connections(self):

        while self.running:

            try:

                client_socket, client_address = (
                    self.server_socket.accept()
                )

                with self.lock:

                    if (
                        len(self.client_handlers)
                        >= settings.MAX_CONNECTIONS
                    ):

                        logger.warning(
                            "Maximum client connections reached."
                        )

                        client_socket.close()
                        continue

                    client_handler = ClientHandler(
                        client_socket,
                        client_address,
                        server=self,
                        database_models=self.database
                    )

                    self.client_handlers.append(
                        client_handler
                    )

                client_handler.start()

                logger.info(
                    "Active client connection: %s",
                    client_address
                )

            except socket.timeout:
                continue

            except OSError:

                if self.running:

                    logger.exception(
                        "Error accepting client connection."
                    )

                break


    # STOP SERVER


    def stop(self):

        if not self.running and self.server_socket is None:
            return

        self.running = False

        logger.info("Stopping messaging server.")

        if self.server_socket is not None:

            try:
                self.server_socket.close()

            except OSError:
                pass

            self.server_socket = None

        with self.lock:

            handlers = list(self.client_handlers)

            self.online_clients.clear()
            self.client_handlers.clear()

        # Close connections outside the registry lock.
        for handler in handlers:

            handler.close_connection()

        logger.info("Messaging server stopped.")

        print("Messaging server stopped.")


# APPLICATION ENTRY POINT


if __name__ == "__main__":

    logging.basicConfig(
        level=getattr(logging, settings.LOG_LEVEL),
        format=settings.LOG_FORMAT
    )

    messaging_server = MessagingServer()

    try:

        messaging_server.start()

    except KeyboardInterrupt:

        print("\nServer shutdown requested.")

        messaging_server.stop()
