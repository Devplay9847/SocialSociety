"""Local HTTP bridge server connecting Chrome extension and StealthTube desktop app."""

from __future__ import annotations

from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import threading
from typing import TYPE_CHECKING, Any

from player_assets import STANDBY_HTML

if TYPE_CHECKING:
    from app import StealthTubeApp

BRIDGE_HOST = "127.0.0.1"
BRIDGE_PORT = 48621


class _BridgeHandler(BaseHTTPRequestHandler):
    app: StealthTubeApp

    def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
        return

    def _send_cors_headers(self) -> None:
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.send_header("Access-Control-Allow-Private-Network", "true")

    def _send_json(self, code: int, payload: dict[str, Any]) -> None:
        raw = json.dumps(payload).encode("utf-8")
        self.send_response(code)
        self._send_cors_headers()
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def _send_html(self, html: str) -> None:
        raw = html.encode("utf-8")
        self.send_response(200)
        self._send_cors_headers()
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def _read_json_body(self) -> dict[str, Any]:
        length = int(self.headers.get("Content-Length", "0") or 0)
        if length <= 0:
            return {}
        raw = self.rfile.read(length)
        try:
            data = json.loads(raw.decode("utf-8"))
            return data if isinstance(data, dict) else {}
        except Exception:
            return {}

    def do_OPTIONS(self) -> None:  # noqa: N802
        self.send_response(204)
        self._send_cors_headers()
        self.end_headers()

    def do_GET(self) -> None:  # noqa: N802
        path = self.path.split("?")[0]
        if path == "/status":
            self._send_json(200, self.app.get_status())
        elif path in ("/", "/standby"):
            self._send_html(STANDBY_HTML)
        else:
            self._send_json(404, {"error": "Not found"})

    def do_POST(self) -> None:  # noqa: N802
        path = self.path.split("?")[0]
        body = self._read_json_body()
        if path == "/play":
            ok, msg = self.app.play_from_bridge(body)
            code = 200 if ok else 400
            status = self.app.get_status()
            status["message"] = msg
            self._send_json(code, status)
        elif path == "/control":
            self.app.handle_control(body)
            self._send_json(200, self.app.get_status())
        else:
            self._send_json(404, {"error": "Not found"})


class BridgeServer:
    """Runs the local HTTP bridge in a daemon thread."""

    def __init__(self, app: StealthTubeApp, host: str = BRIDGE_HOST, port: int = BRIDGE_PORT) -> None:
        self._app = app
        self._host = host
        self._port = port
        self._httpd: ThreadingHTTPServer | None = None
        self._thread: threading.Thread | None = None

    def start(self) -> None:
        handler_cls = type("BoundBridgeHandler", (_BridgeHandler,), {"app": self._app})
        ThreadingHTTPServer.allow_reuse_address = True
        self._httpd = ThreadingHTTPServer((self._host, self._port), handler_cls)
        self._thread = threading.Thread(target=self._httpd.serve_forever, name="StealthBridge", daemon=True)
        self._thread.start()

    def stop(self) -> None:
        if self._httpd:
            try:
                self._httpd.shutdown()
                self._httpd.server_close()
            except Exception:
                pass
