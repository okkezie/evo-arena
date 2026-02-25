import socket
import json
import threading
import uuid
from typing import Optional, Tuple, Dict, Any, Callable
from engine import GameTheoryEngine

class NetworkGameServer:
    def __init__(self, host: str = '0.0.0.0', port: int = 0):
        self.host = host
        self.port = port
        self.server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.server_socket.bind((self.host, self.port))
        self.port = self.server_socket.getsockname()[1]  # Update port if 0 was passed
        self.client_socket: Optional[socket.socket] = None
        self.addr: Optional[Tuple[str, int]] = None
        self.session_id = str(uuid.uuid4())
        self.running = False
        self.game_engine: Optional[GameTheoryEngine] = None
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
                data = json.dumps(message).encode('utf-8')
                self.client_socket.sendall(data)
            except Exception as e:
                print(f"Error sending message: {e}")
                
    def receive_message(self) -> Optional[Dict[str, Any]]:
        if self.client_socket:
            try:
                data = self.client_socket.recv(4096)
                if not data:
                    return None
                return json.loads(data.decode('utf-8'))
            except Exception as e:
                print(f"Error receiving message: {e}")
                return None
        return None
        
    def close(self):
        self.running = False
        if self.client_socket:
            self.client_socket.close()
        if self.server_socket:
            self.server_socket.close()

class NetworkGameClient:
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
                data = json.dumps(message).encode('utf-8')
                self.client_socket.sendall(data)
            except Exception as e:
                print(f"Error sending message: {e}")
                
    def receive_message(self) -> Optional[Dict[str, Any]]:
        if self.connected:
            try:
                data = self.client_socket.recv(4096)
                if not data:
                    return None
                return json.loads(data.decode('utf-8'))
            except Exception as e:
                print(f"Error receiving message: {e}")
                return None
        return None
        
    def close(self):
        self.connected = False
        if self.client_socket:
            self.client_socket.close()
