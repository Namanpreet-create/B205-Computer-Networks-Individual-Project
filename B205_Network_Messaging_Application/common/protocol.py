
import json
import struct


HEADER_SIZE = 4

# Maximum permitted JSON message size: 10 MB
MAX_MESSAGE_SIZE = 10 * 1024 * 1024


def encode_message(message):

    if not isinstance(message, dict):
        raise TypeError("Message must be a dictionary.")

    payload = json.dumps(message).encode("utf-8")

    if not payload or len(payload) > MAX_MESSAGE_SIZE:
        raise ValueError("Invalid message size.")

    header = struct.pack("!I", len(payload))

    return header + payload


def receive_exactly(sock, size):


    data = bytearray()

    while len(data) < size:

        chunk = sock.recv(size - len(data))

        if not chunk:
            raise ConnectionError(
                "The remote connection was closed."
            )

        data.extend(chunk)

    return bytes(data)


def receive_message(sock):


    header = receive_exactly(sock, HEADER_SIZE)

    message_length = struct.unpack("!I", header)[0]

    if message_length <= 0 or message_length > MAX_MESSAGE_SIZE:
        raise ValueError("Invalid message length.")

    payload = receive_exactly(sock, message_length)

    try:
        message = json.loads(payload.decode("utf-8"))

    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise ValueError("Invalid JSON payload.") from error

    if not isinstance(message, dict):
        raise ValueError("Expected a JSON object.")

    return message
