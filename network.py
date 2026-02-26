import socket
import struct
import json
import threading
import uuid
from typing import Optional, Tuple, Dict, Any, Callable, List

# ---------------------------------------------------------------------------
# Helpers: length-prefixed framing for reliable TCP message delivery
# Each message is sent as: [4-byte big-endian length][JSON payload bytes]
# ---------------------------------------------------------------------------

def _send_framed(sock: socket.socket, message: Dict[str, Any]) -> None:
    """Send a JSON message with a 4-byte length prefix."""
    data = json.dumps(message).encode('utf-8')
    header = struct.pack('!I', len(data))
    sock.sendall(header + data)


def _recv_exact(sock: socket.socket, n: int) -> bytes:
    """Receive exactly *n* bytes from *sock*, or raise on disconnect."""
    buf = bytearray()
    while len(buf) < n:
        chunk = sock.recv(n - len(buf))
        if not chunk:
            raise ConnectionError("Connection closed while receiving data")
        buf.extend(chunk)
    return bytes(buf)


def _recv_framed(sock: socket.socket) -> Optional[Dict[str, Any]]:
    """Receive a length-prefixed JSON message. Returns None on clean disconnect."""
    try:
        header = _recv_exact(sock, 4)
    except ConnectionError:
        return None
    length = struct.unpack('!I', header)[0]
    data = _recv_exact(sock, length)
    return json.loads(data.decode('utf-8'))


class NetworkGameServer:
    """TCP game server. Hosts a single game session and waits for one client."""

    def __init__(self, host: str = '0.0.0.0', port: int = 0):
        self.host = host
        self.port = port
        self.server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.server_socket.bind((self.host, self.port))
        self.port = self.server_socket.getsockname()[1]  # Update port if 0 was passed
        self.client_socket: Optional[socket.socket] = None
        self.addr: Optional[Tuple[str, int]] = None
        self.session_id = str(uuid.uuid4())
        self.running = False
        self.game_config: Dict[str, Any] = {}

    def start(self):
        self.running = True
        self.server_socket.listen(1)
        print(f"Server started on {self.host}:{self.port}")
        print(f"Session ID: {self.session_id}")

    def wait_for_client(self):
        print("Waiting for client connection...")
        self.client_socket, self.addr = self.server_socket.accept()
        print(f"Client connected from {self.addr}")

    def send_message(self, message: Dict[str, Any]):
        if self.client_socket:
            try:
                _send_framed(self.client_socket, message)
            except Exception as e:
                print(f"Error sending message: {e}")

    def receive_message(self) -> Optional[Dict[str, Any]]:
        if self.client_socket:
            try:
                return _recv_framed(self.client_socket)
            except Exception as e:
                print(f"Error receiving message: {e}")
                return None
        return None

    def close(self):
        self.running = False
        try:
            if self.client_socket:
                self.client_socket.close()
        except Exception:
            pass
        try:
            if self.server_socket:
                self.server_socket.close()
        except Exception:
            pass


class NetworkGameClient:
    """TCP game client. Connects to a NetworkGameServer."""

    def __init__(self):
        self.client_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.connected = False

    def connect(self, host: str, port: int):
        try:
            self.client_socket.connect((host, port))
            self.connected = True
            print(f"Connected to server at {host}:{port}")
        except Exception as e:
            print(f"Connection failed: {e}")
            self.connected = False

    def send_message(self, message: Dict[str, Any]):
        if self.connected:
            try:
                _send_framed(self.client_socket, message)
            except Exception as e:
                print(f"Error sending message: {e}")

    def receive_message(self) -> Optional[Dict[str, Any]]:
        if self.connected:
            try:
                return _recv_framed(self.client_socket)
            except Exception as e:
                print(f"Error receiving message: {e}")
                return None
        return None

    def close(self):
        self.connected = False
        try:
            if self.client_socket:
                self.client_socket.close()
        except Exception:
            pass
