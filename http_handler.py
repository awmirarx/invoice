# http_handler.py
# اصل SRP: این فایل فقط برای مدیریت پروتکل HTTP است.

import json
from http.server import BaseHTTPRequestHandler
from urllib.parse import urlparse
from pathlib import Path


class AppHandler(BaseHTTPRequestHandler):
    router = None
    service = None
    static_root = None

    def do_GET(self):
        self._handle()

    def do_POST(self):
        self._handle()

    def do_PUT(self):
        self._handle()

    def do_DELETE(self):
        self._handle()

    def _handle(self):
        path = urlparse(self.path).path
        if path.startswith("/api/"):
            try:
                # رفع باگ: جلوگیری از هک با Content-Length منفی
                size = int(self.headers.get("Content-Length", "0"))
                if size < 0 or size > 300000:
                    raise ValueError("درخواست بیش از حد بزرگ است.")

                # رفع باگ: جلوگیری از کرش سرور اگه JSON آرایه بود
                data = json.loads(self.rfile.read(size)) if size else {}
                if not isinstance(data, dict):
                    raise ValueError("بدنه درخواست باید یک شیء JSON باشد.")

                result = self.router.dispatch(self.command, path, data, self.service)
                self._send(json.dumps(result, ensure_ascii=False).encode(), "application/json")

            except ValueError as e:
                self._send(json.dumps({"error": str(e)}, ensure_ascii=False).encode(), "application/json", 400)
            except LookupError as e:
                self._send(json.dumps({"error": str(e)}, ensure_ascii=False).encode(), "application/json", 404)
            except Exception:
                self._send(json.dumps({"error": "خطای داخلی سرور"}, ensure_ascii=False).encode(), "application/json",
                           500)
        else:
            files = {
                "/": ("index.html", "text/html; charset=utf-8"),
                "/app.js": ("app.js", "text/javascript; charset=utf-8"),
                "/style.css": ("style.css", "text/css; charset=utf-8"),
                "/fonts/Vazirmatn[wght].woff2": (
                    "fonts/Vazirmatn[wght].woff2",
                    "font/woff2"
                )
}
            if path not in files:
                self.send_error(404)
                return
            name, mime = files[path]
            try:
                self._send((self.static_root / name).read_bytes(), mime)
            except OSError:
                self.send_error(500)

    def _send(self, data, mime, status=200):
        self.send_response(status)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(data)