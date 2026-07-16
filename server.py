import os
import socket
import threading
import mimetypes
import urllib.parse
from datetime import datetime

DEFAULT_HOST = "127.0.0.1"
DEFAULT_PORT = 8000
BUFFER_SIZE = 8192


class HTTPError(Exception):
    def __init__(self, status_code, reason):
        self.status_code = status_code
        self.reason = reason
        super().__init__(f"{status_code} {reason}")


class HTTPServer:
    def __init__(self, host=DEFAULT_HOST, port=DEFAULT_PORT, root="public"):
        self.host = host
        self.port = port
        self.root = os.path.abspath(root)
        self.socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.shutdown_flag = threading.Event()
        self.thread = None

    def start(self):
        self.socket.bind((self.host, self.port))
        self.socket.listen(5)
        self.port = self.socket.getsockname()[1]
        self.thread = threading.Thread(target=self.serve_forever, daemon=True)
        self.thread.start()

    def serve_forever(self):
        while not self.shutdown_flag.is_set():
            try:
                client_socket, _ = self.socket.accept()
            except OSError:
                break
            thread = threading.Thread(target=self.handle_client, args=(client_socket,))
            thread.daemon = True
            thread.start()

    def shutdown(self):
        self.shutdown_flag.set()
        try:
            self.socket.shutdown(socket.SHUT_RDWR)
        except OSError:
            pass
        self.socket.close()
        if self.thread:
            self.thread.join(timeout=2)

    def handle_client(self, client_socket):
        with client_socket:
            client_socket.settimeout(5)
            request_data = b""
            while b"\r\n\r\n" not in request_data and len(request_data) < BUFFER_SIZE:
                try:
                    chunk = client_socket.recv(1024)
                except OSError:
                    return
                if not chunk:
                    break
                request_data += chunk

            if not request_data:
                return

            try:
                response = self.build_response(request_data)
            except HTTPError as error:
                response = self.build_error_response(error)

            try:
                client_socket.sendall(response)
            except OSError:
                pass

    def build_response(self, request_data):
        request_text = request_data.decode("iso-8859-1")
        method, target, version, headers = self.parse_request(request_text)
        if method not in ("GET", "HEAD"):
            raise HTTPError(501, "Not Implemented")

        path = urllib.parse.unquote(target.split("?", 1)[0])
        if path == "/":
            path = "/index.html"

        normalized_path = os.path.normpath(path)
        if normalized_path.startswith("../") or ".." in normalized_path.split(os.sep):
            raise HTTPError(400, "Bad Request")

        file_path = os.path.join(self.root, normalized_path.lstrip("/"))
        file_path = os.path.abspath(file_path)
        if not file_path.startswith(self.root):
            raise HTTPError(400, "Bad Request")

        if not os.path.exists(file_path) or not os.path.isfile(file_path):
            raise HTTPError(404, "Not Found")

        with open(file_path, "rb") as file_handle:
            body = file_handle.read()

        content_type, _ = mimetypes.guess_type(file_path)
        if content_type is None:
            content_type = "application/octet-stream"

        status_line = "HTTP/1.1 200 OK"
        headers_out = {
            "Date": self.date_header(),
            "Server": "CustomPythonHTTPServer/1.0",
            "Content-Type": content_type,
            "Content-Length": str(len(body)),
            "Connection": "close",
        }

        header_lines = [status_line] + [f"{name}: {value}" for name, value in headers_out.items()]
        response = "\r\n".join(header_lines).encode("iso-8859-1") + b"\r\n\r\n"
        if method == "HEAD":
            return response
        return response + body

    def build_error_response(self, error):
        body = f"<html><body><h1>{error.status_code} {error.reason}</h1></body></html>".encode("utf-8")
        status_line = f"HTTP/1.1 {error.status_code} {error.reason}"
        headers_out = {
            "Date": self.date_header(),
            "Server": "CustomPythonHTTPServer/1.0",
            "Content-Type": "text/html; charset=utf-8",
            "Content-Length": str(len(body)),
            "Connection": "close",
        }
        header_lines = [status_line] + [f"{name}: {value}" for name, value in headers_out.items()]
        return "\r\n".join(header_lines).encode("iso-8859-1") + b"\r\n\r\n" + body

    def parse_request(self, request_text):
        lines = request_text.split("\r\n")
        if not lines or lines[0] == "":
            raise HTTPError(400, "Bad Request")

        request_line = lines[0].strip()
        parts = request_line.split()
        if len(parts) != 3:
            raise HTTPError(400, "Bad Request")

        method, target, version = parts
        if version not in ("HTTP/1.0", "HTTP/1.1"):
            raise HTTPError(400, "Bad Request")

        headers = {}
        for line in lines[1:]:
            if not line:
                break
            if ":" not in line:
                raise HTTPError(400, "Bad Request")
            name, value = line.split(":", 1)
            headers[name.strip().title()] = value.strip()

        return method, target, version, headers

    @staticmethod
    def date_header():
        return datetime.utcnow().strftime("%a, %d %b %Y %H:%M:%S GMT")


def run_server(host=DEFAULT_HOST, port=DEFAULT_PORT, root="public"):
    server = HTTPServer(host=host, port=port, root=root)
    try:
        server.start()
        print(f"Serving HTTP on {host} port {server.port} (http://{host}:{server.port}/) ...")
        while True:
            server.shutdown_flag.wait(1)
    except KeyboardInterrupt:
        print("Shutting down server.")
    finally:
        server.shutdown()


if __name__ == "__main__":
    import sys

    port_arg = DEFAULT_PORT
    if len(sys.argv) >= 2:
        try:
            port_arg = int(sys.argv[1])
        except ValueError:
            print("Port must be an integer.")
            sys.exit(1)

    run_server(port=port_arg)
