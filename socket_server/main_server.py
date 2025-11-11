import logging
import socket

# import time
from helpers import (
    get_request_data,
    read_http_request,
    send_response_and_close,
)
from socket_server import SocketServer

logger = logging.getLogger("replicated-log-app")


class MainSocketServer(SocketServer):
    def __init__(self, host: str, port: int):
        super().__init__(host, port)
        logger.info("Starting Main Socket Server")
        self.secondaries = set()  # Store (host, port) tuples of secondary servers

    def replicate_message(self, msg: str):
        """Replicate message to all registered secondary servers."""
        disconnected = set()

        for secondary in self.secondaries:
            try:
                with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                    # s.settimeout(15)
                    s.connect(secondary)
                    # Send POST request to secondary
                    request = (
                        f"POST /messages\r\nContent-Length: {len(msg)}\r\n\r\n{msg}"
                    )
                    s.sendall(request.encode())
                    response = s.recv(1024).decode()
                    if not response.startswith("HTTP/1.1 200"):
                        logger.error(f"Failed to replicate to {secondary}: {response}")
                        disconnected.add(secondary)
            except Exception as e:
                logger.error(f"Failed to replicate to {secondary}: {e}")
                disconnected.add(secondary)

        # Remove disconnected secondaries
        self.secondaries -= disconnected

        return True

    def handle_routing(self, method: str, path: str, conn: socket, data: str):
        if method == "POST" and path == "/messages":
            with self.lock:
                self.messages.append(data)
                is_replicated = self.replicate_message(data)

                if is_replicated:
                    send_response_and_close(conn, 200, "OK", "Message stored")

        elif method == "GET" and path == "/messages":
            with self.lock:
                messages = "\r\n".join(self.messages)
                send_response_and_close(conn, 200, "OK", messages)

        elif method == "POST" and path == "/register/secondary":
            parsed_data = get_request_data(data)
            try:
                secondary_addr = (
                    str(parsed_data.get("host")),
                    int(parsed_data.get("port")),
                )

                with self.lock:
                    self.secondaries.add(secondary_addr)

                logger.info(f"Registered secondary server at {secondary_addr}")
                send_response_and_close(conn, 200, "OK", "Registration successful")
            except Exception as e:
                logger.error(f"Invalid registration data: {e}")
                send_response_and_close(
                    conn, 400, "Bad Request", "Invalid registration data"
                )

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

                # Handle different endpoints
                self.handle_routing(method, path, conn, data)

            except Exception as e:
                logger.error(f"[-] Error handling {addr}: {e}")

        logger.info(f"[-] Disconnected {addr}")
