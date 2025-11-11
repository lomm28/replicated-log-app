import json
import socket


def get_request_data(request_line: str) -> str:
    # Normalize line endings and split
    if "\r\n" in request_line:
        req_data = request_line.split("\r\n")[-1]
    else:
        req_data = request_line.split("\n")[-1]

    if req_data:
        try:
            json_data = json.loads(req_data)
            return json_data
        except json.JSONDecodeError:
            return req_data


def read_http_request(conn: socket) -> tuple[str | None, dict, str]:
    # read request line
    def read_line():
        buf = b""
        while not buf.endswith(b"\r\n"):
            chunk = conn.recv(1)
            if not chunk:
                break
            buf += chunk
        return buf.decode("utf-8", errors="replace").rstrip("\r\n")

    request_line = read_line()
    if not request_line:
        return None, {}, ""

    headers = {}
    while True:
        line = read_line()
        if line == "":
            break
        if ":" in line:
            k, v = line.split(":", 1)
            headers[k.strip()] = v.strip()

    body = ""
    content_length = int(headers.get("Content-Length", 0))
    if content_length > 0:
        # read exactly content_length bytes
        body_bytes = b""
        remaining = content_length
        while remaining > 0:
            chunk = conn.recv(min(4096, remaining))
            if not chunk:
                break
            body_bytes += chunk
            remaining -= len(chunk)
        body = body_bytes.decode("utf-8", errors="replace")

    return request_line, headers, body


def send_response_and_close(
    conn: socket, status_code=200, reason="OK", body=""
) -> None:
    # body: str
    body_bytes = body.encode()
    headers = [
        f"HTTP/1.1 {status_code} {reason}",
        f"Content-Length: {len(body_bytes)}",
        "Content-Type: text/plain; charset=utf-8",
        "Connection: close",
        "",  # end of headers
        "",  # a blank line before body
    ]
    header_block = "\r\n".join(headers).encode()
    conn.sendall(header_block + body_bytes)
