"""Loopback-only HTTP adapter for the local inventory example."""
import ipaddress
import json
import re
import socket
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit

from .shared import InventoryError
from .store import InventoryStore

MAX_BODY = 64 * 1024


def _invalid(message):
    return InventoryError("INVALID_INPUT", message, 400)


def _object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate JSON key")
        result[key] = value
    return result


def _constant(value):
    raise ValueError("Non-finite JSON value")


def make_server(path, host="127.0.0.1", port=0):
    """Create a stopped HTTP server; caller owns serve_forever/shutdown/close."""
    try:
        address = ipaddress.IPv4Address(host)
    except (ValueError, TypeError) as exc:
        raise _invalid("HTTP host must be an IPv4 loopback address") from exc
    if not address.is_loopback:
        raise _invalid("HTTP host must be a loopback address")
    store = InventoryStore(path)

    class Handler(BaseHTTPRequestHandler):
        def setup(self):
            super().setup()
            self.connection.settimeout(5)

        def log_message(self, format, *args):
            pass

        def _reply(self, status, value):
            payload = json.dumps(value, ensure_ascii=False, allow_nan=False).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(payload)))
            self.send_header("Connection", "close")
            self.end_headers()
            self.close_connection = True
            if self.command != "HEAD":
                self.wfile.write(payload)

        def send_error(self, code, message=None, explain=None):
            self._reply(code, InventoryError("INVALID_INPUT", "Unsupported or malformed HTTP request", code).to_dict())

        def _body(self, fields):
            lengths = self.headers.get_all("Content-Length", [])
            if self.headers.get("Transfer-Encoding") or len(lengths) != 1:
                raise _invalid("Exactly one Content-Length is required")
            raw_length = lengths[0]
            if not re.fullmatch(r"[0-9]+", raw_length) or len(raw_length) > 10:
                raise _invalid("Invalid Content-Length")
            length = int(raw_length)
            if length > MAX_BODY:
                raise _invalid("JSON body exceeds 64 KiB")
            if self.headers.get("Content-Type", "application/json").split(";", 1)[0].strip().lower() != "application/json":
                raise _invalid("Content-Type must be application/json")
            try:
                data = self.rfile.read(length)
                if len(data) != length:
                    raise ValueError("Incomplete body")
                body = json.loads(data.decode("utf-8"), object_pairs_hook=_object, parse_constant=_constant)
            except (ValueError, UnicodeError, RecursionError, socket.timeout) as exc:
                raise _invalid("Malformed JSON body") from exc
            if not isinstance(body, dict) or set(body) != set(fields):
                raise _invalid("JSON fields must be: " + ", ".join(fields))
            return body

        def _route(self):
            parsed = urlsplit(self.path)
            if parsed.query or parsed.fragment or parsed.scheme or parsed.netloc:
                raise InventoryError("NOT_FOUND", "Unknown endpoint", 404)
            return parsed.path

        def _dispatch(self):
            route = self._route()
            if self.command == "GET" and route == "/items":
                return 200, {"items": store.list_items()}
            if self.command == "POST" and route == "/items":
                data = self._body(("sku", "name", "quantity"))
                return 201, {"item": store.create_item(**data)}
            match = re.fullmatch(r"/items/([A-Za-z0-9_-]{1,40})/adjust", route)
            if self.command == "POST" and match:
                data = self._body(("delta",))
                return 200, {"item": store.adjust_stock(match[1], data["delta"])}
            raise InventoryError("NOT_FOUND", "Unknown endpoint", 404)

        def _handle(self):
            try:
                status, result = self._dispatch()
            except InventoryError as exc:
                status, result = exc.status, exc.to_dict()
            except (ValueError, RecursionError):
                exc = _invalid("Malformed request")
                status, result = exc.status, exc.to_dict()
            try:
                self._reply(status, result)
            except (BrokenPipeError, ConnectionResetError, socket.timeout):
                self.close_connection = True

        do_GET = _handle
        do_POST = _handle

    server = ThreadingHTTPServer((str(address), port), Handler)
    server.daemon_threads = True
    return server
