#!/usr/bin/env python3
"""Local web server for the ticker-first DCF calculator."""

from __future__ import annotations

import json
from http import HTTPStatus
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from dcf_core import fetch_company_snapshot


WORKSPACE = Path("/workspace")


class DcfRequestHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(WORKSPACE), **kwargs)

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        if parsed.path == "/api/company":
            self.handle_company_api(parsed.query)
            return
        if parsed.path == "/":
            self.path = "/dcf_calculator.html"
        super().do_GET()

    def handle_company_api(self, query: str) -> None:
        params = parse_qs(query)
        ticker = (params.get("ticker") or [""])[0].strip()
        if not ticker:
            self.send_json({"error": "Ticker is required."}, status=HTTPStatus.BAD_REQUEST)
            return

        try:
            snapshot = fetch_company_snapshot(ticker)
            self.send_json(snapshot.to_dict())
        except Exception as exc:  # noqa: BLE001
            self.send_json({"error": str(exc)}, status=HTTPStatus.BAD_REQUEST)

    def send_json(self, payload: dict, status: HTTPStatus = HTTPStatus.OK) -> None:
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status.value)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


def main() -> None:
    host = "0.0.0.0"
    port = 8000
    server = ThreadingHTTPServer((host, port), DcfRequestHandler)
    print(f"DCF server running on http://127.0.0.1:{port}")
    server.serve_forever()


if __name__ == "__main__":
    main()
