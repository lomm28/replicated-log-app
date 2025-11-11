import logging
import socket

# import time
from helpers import (
    read_http_request,
    send_response_and_close,
)
from socket_server import SocketServer

logger = logging.getLogger("replicated-log-app")


class SecondarySocketServer(SocketServer):
    def __init__(
        self, host: str, port: int, main_host: str = None, main_port: int = None
    ):
        super().__init__(host, port)
        logger.info("Starting Secondary Socket Server")
        self.main_host = main_host
        self.main_port = main_port
        if main_host and main_port:
            self.register_with_main()

    def register_with_main(self):
        """Register this secondary server with the main server."""
        if not (self.main_host and self.main_port):
            logger.error("Main server host and port not configured")
            return

        try:
            import json

            hostname = socket.gethostname()
            registration_data = {"host": hostname, "port": self.port}

            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                s.connect((self.main_host, self.main_port))
                data = json.dumps(registration_data)
                logger.info(
                    f"Registering with main server at {self.main_host}:{self.main_port}"
                )
                request = f"POST /register/secondary\r\nContent-Length: {len(data)}\r\n\r\n{data}"
                s.sendall(request.encode())
                response = s.recv(1024).decode()

                if response.startswith("HTTP/1.1 200"):
                    logger.info(
                        f"Successfully registered with main server at {self.main_host}:{self.main_port}"
                    )
                else:
                    logger.error(f"Failed to register with main server: {response}")

        except Exception as e:
            logger.error(f"Failed to register with main server: {e}")

    def handle_routing(self, method: str, path: str, conn: socket, data: str):
        if method == "GET" and path == "/messages":
            with self.lock:
                messages = "\r\n".join(self.messages)
                send_response_and_close(conn, 200, "OK", messages)

        elif method == "POST" and path == "/messages":
            with self.lock:
                self.messages.append(data)
                # time.sleep(10)  # Uncomment to simulate slow processing
                send_response_and_close(conn, 200, "OK", "Message stored")

        else:
            send_response_and_close(conn, 404, "Not Found", "Endpoint not found")

    def handle_client(self, conn: socket, addr):
        logger.info(f"[+] Connected by {addr}")
        with conn:
            try:
                request_line, _headers, data = read_http_request(conn)
                if request_line is None:
                    return  # Connection closed or empty request

                parts = request_line.split(" ")
                if len(parts) < 2:
                    send_response_and_close(
                        conn, 400, "Bad Request", "Invalid request format"
                    )
                    return

                method = parts[0]
                path = parts[1]

                logger.info(f"Received data: {data}")

                # Handle different endpoints
                self.handle_routing(method, path, conn, data)
            except Exception as e:
                logger.error(f"[-] Error handling {addr}: {e}")

        logger.info(f"[-] Disconnected {addr}")
