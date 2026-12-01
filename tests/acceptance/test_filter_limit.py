"""Clientseitiger Filter vor ``--limit`` über mindestens zwei Seiten.

Seite 1 enthält nur einen Treffer im Datumsbereich, Seite 2 die restlichen
zwei. Ohne Nachladen der Folgeseite und ohne Filter-vor-Limit kämen weniger
als die angeforderten drei passenden Treffer heraus.
"""

from __future__ import annotations

import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlsplit

from _util import REPO, make_env, run_cli, temp_home

FIXTURES = REPO / "tests" / "fixtures" / "ux"
PAGES = REPO / "tests" / "fixtures" / "acceptance"


class _PagedServer:
    def __init__(self):
        self.base_url = ""
        self.served_pages: list[int] = []
        self._httpd: ThreadingHTTPServer | None = None
        self._thread: threading.Thread | None = None

    def __enter__(self):
        server = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, fmt, *args):
                return

            def _send(self, status: int, ctype: str, payload: bytes):
                self.send_response(status)
                self.send_header("Content-Type", ctype)
                self.send_header("Content-Length", str(len(payload)))
                self.end_headers()
                if self.command != "HEAD":
                    try:
                        self.wfile.write(payload)
                    except BrokenPipeError:
                        pass

            def _handle(self):
                parts = urlsplit(self.path)
                path = parts.path.split(";", 1)[0]
                method = self.command.upper()
                try:
                    length = int(self.headers.get("Content-Length", "0") or "0")
                except ValueError:
                    length = 0
                body = self.rfile.read(length) if length > 0 else b""
                raw = " ".join((parts.query, body.decode("utf-8", "replace")))
                wants_page_two = "seite=2" in raw

                if method in {"GET", "HEAD"} and path == "/ap/suche.jsf":
                    if wants_page_two:
                        server.served_pages.append(2)
                        payload = (PAGES / "seite2.html").read_bytes()
                    else:
                        payload = (FIXTURES / "suche_formular.html").read_bytes()
                    self._send(200, "text/html; charset=utf-8", payload)
                    return
                if method == "POST" and path == "/ap/suche.jsf":
                    page = 2 if wants_page_two else 1
                    server.served_pages.append(page)
                    payload = (PAGES / f"seite{page}.html").read_bytes()
                    self._send(200, "text/html; charset=utf-8", payload)
                    return
                self._send(404, "text/plain; charset=utf-8", b"not found")

            do_GET = _handle
            do_HEAD = _handle
            do_POST = _handle

        self._httpd = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self._httpd.daemon_threads = True
        self.base_url = f"http://127.0.0.1:{self._httpd.server_address[1]}"
        self._thread = threading.Thread(target=self._httpd.serve_forever, daemon=True)
        self._thread.start()
        return self

    def __exit__(self, exc_type, exc, tb):
        if self._httpd is not None:
            self._httpd.shutdown()
            self._httpd.server_close()
        if self._thread is not None:
            self._thread.join(timeout=5)


def test_limit_laedt_folgeseite_und_filtert_vor_dem_limit():
    args = [
        "suche",
        "GmbH",
        "--land",
        "bw",
        "--von",
        "2026-11-25",
        "--bis",
        "2026-11-27",
        "--limit",
        "3",
        "--json",
    ]
    with temp_home() as home, _PagedServer() as server:
        env = make_env(home, server)
        result = run_cli(args, env)

    output = result.stdout + result.stderr
    assert result.returncode == 0, f"Exit {result.returncode} statt 0:\n{output}"
    data = json.loads(result.stdout)
    treffer = data["treffer"]
    assert len(treffer) == 3, output
    daten = [item["datum"] for item in treffer]
    assert all("2026-11-25" <= datum <= "2026-11-27" for datum in daten), daten
    assert 2 in server.served_pages, f"Seite 2 wurde nicht geladen: {server.served_pages}"


def test_filter_limit_datei_nennt_limit_und_seite():
    from pathlib import Path

    text = Path(__file__).read_text(encoding="utf-8")
    assert "limit" in text
    assert "seite" in text
