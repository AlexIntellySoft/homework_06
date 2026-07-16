import os
import socket
import threading
import time
import unittest

from server import HTTPServer


class TestHTTPServer(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.project_root = os.path.dirname(os.path.abspath(__file__))
        cls.public_root = os.path.join(cls.project_root, "public")

    def setUp(self):
        self.server = HTTPServer(host="127.0.0.1", port=0, root=self.public_root)
        self.server.start()
        self.port = self.server.port
        time.sleep(0.05)

    def tearDown(self):
        self.server.shutdown()

    def request(self, request_text):
        with socket.create_connection(("127.0.0.1", self.port), timeout=2) as sock:
            sock.sendall(request_text.encode("iso-8859-1"))
            response = b""
            while True:
                try:
                    chunk = sock.recv(4096)
                except socket.timeout:
                    break
                if not chunk:
                    break
                response += chunk
        return response.decode("iso-8859-1")

    def test_get_root_returns_index(self):
        response = self.request("GET / HTTP/1.1\r\nHost: localhost\r\n\r\n")
        self.assertIn("HTTP/1.1 200 OK", response)
        self.assertIn("Content-Type: text/html", response)
        self.assertIn("HTTP Server Homework", response)

    def test_head_root_returns_headers_only(self):
        response = self.request("HEAD / HTTP/1.1\r\nHost: localhost\r\n\r\n")
        self.assertIn("HTTP/1.1 200 OK", response)
        self.assertIn("Content-Length:", response)
        self.assertNotIn("HTTP Server Homework</h1>", response)

    def test_get_missing_path_returns_404(self):
        response = self.request("GET /missing.html HTTP/1.1\r\nHost: localhost\r\n\r\n")
        self.assertIn("HTTP/1.1 404 Not Found", response)
        self.assertIn("Content-Type: text/html", response)

    def test_unsupported_method_returns_501(self):
        response = self.request("POST / HTTP/1.1\r\nHost: localhost\r\n\r\n")
        self.assertIn("HTTP/1.1 501 Not Implemented", response)

    def test_bad_request_returns_400(self):
        response = self.request("BADREQUEST\r\n\r\n")
        self.assertIn("HTTP/1.1 400 Bad Request", response)


if __name__ == "__main__":
    unittest.main()
