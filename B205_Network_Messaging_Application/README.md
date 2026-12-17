# B205 Network Messaging Application

A Python client-server messaging application developed for the B205 Computer Networks individual project. The application uses TCP sockets for network communication, a length-prefixed JSON protocol for message framing, a Tkinter graphical interface, and SQLite for persistent user, contact, message, and file-transfer records.

## 1\. Application features

The submitted source code includes the following functionality:

* User registration and login through the server.
* Password hashing and verification using PBKDF2-HMAC-SHA256 with a random salt.
* TCP client-server communication.
* Private text-message exchange between authenticated users.
* Contact-list management, including adding and removing contacts.
* Retrieval of stored conversation history.
* Image transfer using Base64-encoded image data within JSON messages.
* Server-side image validation and storage, and client-side receipt and display of images.
* SQLite persistence for user accounts, contacts, messages, and file-transfer records.
* Threaded handling of client connections and message processing.
* Input validation, socket timeouts, logging configuration, and application settings.

## 2\. Technology and protocols

|Component|Technology / protocol|Purpose|
|-|-|-|
|Programming language|Python|Application implementation|
|User interface|Tkinter|Desktop graphical interface|
|Transport layer|TCP over IPv4|Reliable client-server data transport|
|Application data format|JSON|Structured request and response messages|
|Message framing|4-byte unsigned network-order length header|Identifies the size of each JSON payload over the TCP stream|
|Character encoding|UTF-8|Encodes JSON message data|
|Image payload|Base64|Represents image bytes within JSON data|
|Database|SQLite|Persistent storage of application records|
|Password storage|PBKDF2-HMAC-SHA256|Salted password hashing and verification|

The protocol implementation is located in `common/protocol.py`. Each outgoing message is encoded as a four-byte length header followed by a UTF-8 JSON payload. The receiver reads the complete header and then the specified payload length. This framing is necessary because TCP provides a byte stream and does not preserve application message boundaries.

## 3\. Project structure

```text
B205\_Network\_Messaging\_Application/
│
├── client/
│   ├── client.py              # TCP client and messaging operations
│   └── gui.py                 # Tkinter graphical user interface
│
├── common/
│   ├── message\_types.py       # Application message-type constants
│   ├── protocol.py            # JSON encoding and TCP message framing
│   ├── security.py            # Password hashing and verification
│   └── validators.py          # Input and filename validation
│
├── config/
│   └── settings.py            # Host, port, limits, paths and logging settings
│
├── database/
│   ├── database.py            # SQLite connection and database initialisation
│   ├── models.py              # Database operations and data models
│   └── messaging.db           # Local SQLite database file (if included)
│
├── server/
│   ├── server.py              # TCP server entry point and client registry
│   ├── client\_handler.py      # Per-client request and connection handling
│   └── auth\_handler.py        # Registration and login handling
│
├── tests/                     # Automated unit and integration tests
├── uploads/
│   ├── images/                # Images stored by the server
│   └── documents/             # Document storage directory
├── downloads/
│   └── received\_images/       # Images received by the client
├── logs/                      # Application log output directory
├── main.py                    # Present in the project archive; currently empty
├── requirements.txt           # Present in the archive; currently empty
└── README.md
```

## 4\. Requirements

* Python 3.10 or later is recommended.
* Tkinter must be available in the Python installation for the desktop interface.
* No third-party Python packages are imported by the application source; the networking, database, JSON, hashing, threading, and GUI functionality uses Python standard-library modules.

The supplied `requirements.txt` is currently empty. Do not expect `pip install -r requirements.txt` to install Tkinter on systems where it is provided as a separate operating-system package.

### Check Python and Tkinter

```bash
python --version
python -m tkinter
```

If the Tkinter test does not open its test window, install the Tkinter package appropriate to your operating system/Python distribution before launching the GUI.

## 5\. Installation and setup

1. Download or clone the project repository.
2. Extract the project folder if it was downloaded as an archive.
3. Open a terminal in the project root directory, the directory containing the `client`, `server`, `common`, `config`, and `database` folders.
4. Confirm that Python and Tkinter are available.
5. No additional pip packages are required by the current source code.

Example:

```bash
git clone <YOUR-GITHUB-REPOSITORY-URL>
cd B205\_Network\_Messaging\_Application
```

Replace the placeholder repository URL with the actual GitHub URL. If the repository folder has a different name, change the `cd` command accordingly.

## 6\. Running the application

The server and graphical client run as separate processes. Start the server first.

### Terminal 1 — start the server

Run this command from the project root:

```bash
python -m server.server
```

The server binds to the host and port configured in `config/settings.py`. The current settings are:

* Host: `0.0.0.0`
* Port: `5000`
* Connection backlog: `10`
* Maximum configured connections: `100`
* Socket timeout: `30` seconds

A successful startup displays a message indicating that the server is listening on the configured host and port. Keep this terminal open while using the application.

### Terminal 2 — start the desktop client

Open a second terminal in the same project root and run:

```bash
python -m client.gui
```

The Tkinter messaging window should open. The GUI creates a client connection using the default client address `127.0.0.1` and the configured server port. For a single-computer demonstration, run both the server and client on the same computer.

### Using the application

1. Start the server and then open the client GUI.
2. Register a user account through the registration interface.
3. Log in with the registered credentials.
4. Add another registered user to the contact list where required.
5. Select a contact and exchange private text messages.
6. Use the image-sharing function to select and send an image.
7. Reopen a conversation to retrieve previously stored message history.
8. Use the contact-management controls to remove a contact when required.
9. Log out and close the client window when finished.

For a two-user demonstration on one computer, open two client instances and sign in using two separately registered accounts. The server must remain running for both clients.

## 7\. Network configuration

Network settings are centralised in `config/settings.py`.

```python
SERVER\_HOST = "0.0.0.0"
SERVER\_PORT = 5000
SERVER\_BACKLOG = 10
MAX\_CONNECTIONS = 100
SOCKET\_TIMEOUT = 30
MAX\_MESSAGE\_SIZE = 10 \* 1024 \* 1024
MAX\_FILE\_SIZE = 10 \* 1024 \* 1024
BUFFER\_SIZE = 4096
```

`0.0.0.0` makes the server listen on the available IPv4 network interfaces. The client currently defaults to `127.0.0.1` in `client/client.py`, which is the loopback address for a same-computer connection. To connect from another computer on the same network, configure the client to use the server computer's reachable LAN IP address, ensure the server is listening on the appropriate interface, and permit the configured TCP port through the host firewall. Only use trusted networks and apply suitable access controls.

## 8\. Database and stored files

The SQLite database path is configured through `DATABASE\_PATH` in `config/settings.py`. The database layer creates and manages records for:

* User accounts and password hashes.
* Contact relationships.
* Text and image message history.
* File-transfer metadata.

The project also defines storage locations for uploaded images and documents, and a client-side directory for received images. These directories are managed by the application configuration and file-handling code. Keep the database and required storage directories available when running the application. Back up the database before removing or replacing it because it contains persistent application records.

## 9\. Logging and error handling

Logging settings are defined in `config/settings.py`, including the log file path, log level, and output format. The server configures logging when launched as a module. Connection failures, invalid messages, and other operational errors are handled by the relevant client, server, protocol, and database components. The configured log directory is `logs/`.

## 10\. Running the tests

The project archive contains automated tests in the `tests/` directory. From the project root, run:

```bash
python -m unittest discover -s tests -v
```

The command discovers and runs the available test cases. Review the terminal output to identify passed tests, failures, or environment-related issues. Do not report that all tests pass unless the command has been run successfully in the target environment.

## 11\. Troubleshooting

|Issue|Checks|
|-|-|
|Client cannot connect|Confirm that the server is running, the configured host and port match, and the port is not blocked by a firewall.|
|Address already in use|Check whether another server process is using TCP port `5000`, or configure an unused port consistently on both server and client.|
|GUI does not open|Confirm that Tkinter is installed and that the system has a graphical desktop session.|
|Import/module errors|Run commands from the project root using the `python -m ...` commands shown above.|
|Message or image transfer fails|Check the server terminal/logs, connection status, file type and configured message/file size limits.|
|Previous messages are missing|Confirm that the application is using the expected SQLite database file and that the database has not been replaced.|

## 12\. Security and deployment considerations

The application hashes passwords using PBKDF2-HMAC-SHA256 with a unique random salt and verifies hashes using a constant-time comparison. The protocol validates message framing and JSON payloads, and the application includes input and filename validation.

The current implementation uses ordinary TCP sockets and does not establish TLS encryption. Therefore, the password hashing mechanism protects stored password representations but does not encrypt network traffic. Do not expose this implementation to the public internet or use real credentials or sensitive information without adding and validating transport encryption, production-grade access controls, and other deployment safeguards.

## 13\. Scope of this repository

This repository documents and contains the Python-based messaging application for Task 1 of the B205 Computer Networks project. The separate Wireshark traffic investigation and firewall analysis for Task 2 should be submitted in the locations and format required by the assessment instructions and included in the overall submission as applicable.

\---

**Project:** B205 Network Messaging Application  
**Architecture:** Client-server  
**Transport:** TCP  
**Application protocol:** Length-prefixed JSON over TCP  
**Database:** SQLite

