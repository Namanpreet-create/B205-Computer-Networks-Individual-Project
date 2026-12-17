
from pathlib import Path


# PROJECT DIRECTORY CONFIGURATION


# Main project directory
PROJECT_ROOT = Path(__file__).resolve().parent.parent

# Application directories
SERVER_DIR = PROJECT_ROOT / "server"
CLIENT_DIR = PROJECT_ROOT / "client"
DATABASE_DIR = PROJECT_ROOT / "database"
COMMON_DIR = PROJECT_ROOT / "common"
CONFIG_DIR = PROJECT_ROOT / "config"
UPLOADS_DIR = PROJECT_ROOT / "uploads"
LOGS_DIR = PROJECT_ROOT / "logs"
TESTS_DIR = PROJECT_ROOT / "tests"


# SERVER NETWORK CONFIGURATION


SERVER_HOST = "0.0.0.0"
SERVER_PORT = 5000

SERVER_BACKLOG = 10
MAX_CONNECTIONS = 100
SOCKET_TIMEOUT = 30


# MESSAGE AND FILE CONFIGURATION


MAX_MESSAGE_SIZE = 10 * 1024 * 1024  # 10 MB
MAX_FILE_SIZE = 10 * 1024 * 1024    # 10 MB

BUFFER_SIZE = 4096


# DATABASE CONFIGURATION


DATABASE_PATH = DATABASE_DIR / "messaging.db"


# FILE STORAGE CONFIGURATION


IMAGE_UPLOAD_DIR = UPLOADS_DIR / "images"
DOCUMENT_UPLOAD_DIR = UPLOADS_DIR / "documents"


# LOGGING CONFIGURATION

LOG_FILE = LOGS_DIR / "messaging_app.log"
LOG_LEVEL = "INFO"
LOG_FORMAT = (
    "%(asctime)s - %(levelname)s - "
    "%(name)s - %(message)s"
)

# APPLICATION CONFIGURATION


APPLICATION_NAME = "B205 Network Messaging Application"
APPLICATION_VERSION = "1.0.0"



# CONFIGURATION TEST


if __name__ == "__main__":

    print("B205 APPLICATION CONFIGURATION TEST")
    print("-----------------------------------")

    print("Application:", APPLICATION_NAME)
    print("Version:", APPLICATION_VERSION)

    print("\nServer Configuration:")
    print("Host:", SERVER_HOST)
    print("Port:", SERVER_PORT)

    print("\nDatabase Configuration:")
    print("Database Path:", DATABASE_PATH)

    print("\nUpload Directories:")
    print("Images:", IMAGE_UPLOAD_DIR)
    print("Documents:", DOCUMENT_UPLOAD_DIR)

    print("\nLogging Configuration:")
    print("Log File:", LOG_FILE)

    print("\nConfiguration loaded successfully.")
