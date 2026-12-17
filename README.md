# B205 Computer Networks – Individual Project

**Module:** B205 Computer Networks  
**Assessment:** Individual Project  
**Repository:** `B205-Computer-Networks-Individual-Project`

## Project overview

This repository contains the practical work for the B205 Computer Networks individual project. It covers two assessment tasks:

1. **Task 1 – Python-Based Network Project:** development of a client-server messaging application.
2. **Task 2 – Wireshark Analysis and Firewall:** examination of captured network traffic and definition of firewall rules to control unauthorised or unnecessary communication.

The repository separates the messaging application from the packet-analysis materials.

## Repository structure

```text
B205-Computer-Networks-Individual-Project/
│
├── B205_Network_Messaging_Application/
│   ├── client/                 # Client networking code and Tkinter GUI
│   ├── common/                 # Protocol, message types, security and validation
│   ├── config/                 # Application settings
│   ├── database/               # SQLite database layer and models
│   ├── server/                 # TCP server and client request handling
│   ├── tests/                  # Application tests
│   ├── uploads/                # Server-side uploaded files
│   ├── downloads/              # Client-side received files
│   ├── logs/                   # Application logs
│   ├── requirements.txt
│   └── README.md               # Detailed Task 1 instructions
│
├── Packet/
│   ├── Packet.pcapng           # Network traffic capture
│   ├── DNS Analysis.png        # DNS traffic evidence
│   ├── ICMP analysis.png       # ICMP traffic evidence
│   ├── udp.png                 # UDP traffic evidence
│   └── ICMP filter evidence    # Filtered traffic for the identified host
│
└── README.md                   # Overall project documentation
```

The application-specific README is located inside `B205_Network_Messaging_Application/` and provides detailed setup and usage instructions.

---

## Task 1 – Python-Based Network Project

### Objective

The first task implements a network messaging application using a **client-server architecture**. A central server manages client connections and processes requests, allowing users to communicate through a desktop application.

### Main application functionality

- User registration and login.
- Private text-message sending and receiving.
- Contact management, including adding and removing contacts.
- Retrieval of previously stored conversation history.
- Image transfer between users.
- Persistent application records using SQLite.
- Threaded handling of client connections.

### Technologies and protocols

| Component | Implementation | Purpose |
|---|---|---|
| Programming language | Python | Application development |
| User interface | Tkinter | Desktop graphical interface |
| Network architecture | Client-server | Centralised communication management |
| Transport protocol | TCP | Reliable data transmission |
| Application data format | JSON | Structured requests and responses |
| Message framing | 4-byte length header | Defines message boundaries over the TCP stream |
| Character encoding | UTF-8 | Text encoding |
| Image representation | Base64 | Carries image data within JSON messages |
| Database | SQLite | Persistent storage of users, contacts and messages |
| Password protection | PBKDF2-HMAC-SHA256 | Password hashing and verification |

### Communication process

1. The server starts and listens for client connections.
2. A client connects to the server using TCP.
3. The user registers or submits login credentials.
4. The server processes the request and validates the credentials.
5. Authenticated users can exchange private messages and manage contacts.
6. Image data is encoded for transmission and processed by the server.
7. Message and related application records are stored in SQLite for later retrieval.

### Running the application

Run the commands from the `B205_Network_Messaging_Application` directory. Start the server before launching a client.

**Terminal 1 – start the server:**

```bash
python -m server.server
```

**Terminal 2 – start the client interface:**

```bash
python -m client.gui
```

For a local demonstration, the client connects to the server on the same computer. To use another computer on the network, configure the client to use the server's reachable IP address and ensure the listening port is permitted by the firewall.

Refer to `B205_Network_Messaging_Application/README.md` for detailed installation, configuration, usage, testing and troubleshooting instructions.

---

## Task 2 – Wireshark Analysis and Firewall

### Objective

The second task analyses the supplied network traffic capture using Wireshark. The investigation considers protocol behaviour, communication involving internal and external network nodes, and potential security implications. The findings inform firewall rules using **DROP** and **PERMIT** actions.

### Protocols examined

| Protocol | Network function | Security consideration |
|---|---|---|
| ICMP | Supports diagnostic communication, including Echo Request and Echo Reply | Unusual or excessive ICMP traffic may indicate scanning or network reconnaissance; legitimate diagnostic use must also be considered. |
| DNS | Resolves domain names into IP addresses | Unapproved external DNS services can reduce visibility and bypass organisational name-resolution controls. |
| UDP | Provides connectionless transport with low protocol overhead | Unrestricted UDP traffic may permit unnecessary communication with external hosts. |

### Analysis performed

- Examined ICMP Echo Request and Echo Reply traffic.
- Investigated DNS queries and the use of DNS transport ports.
- Examined UDP traffic and its transport-layer role.
- Applied the Wireshark display filter `icmp && ip.addr == 192.168.43.9` to isolate ICMP traffic associated with the identified internal host.
- Considered the operational purpose and security implications of observed traffic rather than assuming that protocol use alone establishes malicious activity.

### Firewall rule approach

The firewall policy developed for the analysis includes these rule categories:

| Direction | Protocol / port | Address or traffic | Action | Purpose |
|---|---|---|---|---|
| Outbound | All protocols | `174.137.42.65` | DROP | Blocks outbound communication if the external address is confirmed as unauthorised. |
| Inbound | All protocols | Source `174.137.42.65` | DROP | Blocks incoming traffic from the external address if confirmed as unauthorised. |
| Inbound | All protocols | Unsolicited incoming connections | DROP | Blocks unsolicited inbound connections unless an applicable allow rule exists. |
| Outbound | UDP port 53 | `192.168.43.1` | PERMIT | Allows DNS queries to the identified gateway/DNS server. |
| Outbound | TCP port 53 | `192.168.43.1` | PERMIT | Allows TCP-based DNS communication when required. |
| Outbound | TCP port 443 | HTTPS destinations | PERMIT | Allows secure outbound web communication. |

These rules reflect the analysis documented for the project. They should be checked against legitimate network requirements, approved DNS configuration and both internet connections before deployment. They represent an assessment configuration, not a claim that a production firewall has been deployed.

### Evidence

The `Packet/` directory contains the packet capture and supporting protocol-analysis screenshots used in the investigation. The written assessment report should provide the interpretation of each figure and the complete firewall-rule descriptions.

---

## Assessment coverage

| Assessment task | Work represented |
|---|---|
| Task 1 – Python-Based Network Project | Messaging application source code, application components and detailed application README |
| Task 2 – Wireshark Analysis and Firewall | Packet capture and supporting traffic-analysis screenshots; findings and firewall-rule explanations are documented in the assessment report |

## Important notes

- The Python application and packet-analysis materials are stored in separate folders.
- The packet capture is retained as analysis evidence; screenshots support the interpretation of the selected protocols and traffic filters.
- Firewall rules should not be applied to a live network without validating addresses, permitted services, business requirements and both internet connections.
- Do not commit passwords, private credentials or other sensitive information to the public repository.
- Ensure the GitHub repository remains accessible to the tutor.
- The assessment brief requires the final report to include the Git repository link. Follow the assessment deadline and do not modify the repository after the submission deadline.

## Author

**B205 Computer Networks – Individual Project**
