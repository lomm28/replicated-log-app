import logging
import socket
import threading

# import time
from abc import ABC, abstractmethod

logger = logging.getLogger("replicated-log-app")


class SocketServer(ABC):
    def __init__(self, host: str, port: int):
        self.host: str = host
        self.port: int = port
        self.lock = threading.Lock()
        self.messages = []

    def start_server(self):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.bind((self.host, self.port))
            s.listen()
            logger.info(f"[*] Server listening on {self.host}:{self.port}")

            while True:
                conn, addr = s.accept()
                threading.Thread(
                    target=self.handle_client, args=(conn, addr), daemon=True
                ).start()

    @abstractmethod
    def handle_client(self, conn, addr):
        pass

    @abstractmethod
    def handle_routing(self, method: str, path: str, conn: socket, data: str):
        pass
