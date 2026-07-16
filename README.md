# HTTP Server Homework

Simple partial HTTP server implementation in Python.

Features:
- GET and HEAD methods
- HTTP/1.0 and HTTP/1.1 request handling
- Static file serving from `public/`
- Correct `Content-Length` and `Content-Type` headers
- 400 for malformed requests, 404 for missing files, 501 for unsupported methods

Usage:

```bash
python server.py 8000
```

Then open `http://localhost:8000/` in the browser.

Run tests:

```bash
python -m unittest test_server.py
```
