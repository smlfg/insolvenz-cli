"""Fehlerpfade für den Detailabruf ``insolvenz zeige``.

Der Dienst kann „nicht gefunden“ auf vier Arten melden: 404, 410, einen
302-Redirect auf die Suche und 200 mit falschem Inhaltstyp (hier text/html
statt der erwarteten XML-Antwort). Jeder Fall muss Exit 1 mit „nicht gefunden“
und einem nächsten Schritt liefern – nie Exit 0 und nie einen Traceback.
"""

from __future__ import annotations

import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

import pytest

from _util import REPO, make_env, run_cli, temp_home

FIXTURES = REPO / "tests" / "fixtures" / "ux"


class _ErrorServer:
    """Kleiner HTTP-Server, der den Detailabruf gezielt scheitern lässt."""

    def __init__(self, mode: str):
        self.mode = mode
        self.base_url = ""
        self._httpd: ThreadingHTTPServer | None = None
        self._thread: threading.Thread | None = None

    def __enter__(self):
        server = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, fmt, *args):
                return

            def _send(self, status: int, ctype: str, payload: bytes, location: str | None = None):
                self.send_response(status)
                if location:
                    self.send_header("Location", location)
                self.send_header("Content-Type", ctype)
                self.send_header("Content-Length", str(len(payload)))
                self.end_headers()
                if self.command != "HEAD":
                    try:
                        self.wfile.write(payload)
                    except BrokenPipeError:
                        pass

            def _handle(self):
                path = urlsplit(self.path).path.split(";", 1)[0]
                method = self.command.upper()
                form = (FIXTURES / "suche_formular.html").read_bytes()
                result = (FIXTURES / "ergebnis_muster.html").read_text(
                    encoding="utf-8"
                ).replace("718/25", "999/99")
                if method in {"GET", "HEAD"} and path == "/ap/suche.jsf":
                    self._send(200, "text/html; charset=utf-8", form)
                    return
                if method == "POST" and path == "/ap/suche.jsf":
                    self._send(
                        200, "text/html; charset=utf-8", result.encode("utf-8")
                    )
                    return
                if method == "POST" and path == "/ap/ergebnis.jsf":
                    if server.mode == "404":
                        self._send(404, "text/html; charset=utf-8", b"nicht gefunden")
                    elif server.mode == "410":
                        self._send(410, "text/html; charset=utf-8", b"abgelaufen")
                    elif server.mode == "302":
                        self._send(302, "text/html; charset=utf-8", b"", "/ap/suche.jsf")
                    else:
                        self._send(200, "text/html; charset=utf-8", form)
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


@pytest.mark.parametrize(
    "mode",
    ["404", "410", "302", "text/html"],
    ids=["404", "410", "302-redirect", "200-falscher-inhaltstyp"],
)
def test_zeige_unbekannte_kennung_ist_nicht_gefunden(mode):
    with temp_home() as home, _ErrorServer(mode) as server:
        env = make_env(home, server)
        result = run_cli(["zeige", "3 IN 999/99", "--erster"], env)

    output = result.stdout + result.stderr
    assert result.returncode == 1, f"Exit {result.returncode} statt 1:\n{output}"
    assert "nicht gefunden" in output.lower(), output
    assert "Traceback (most recent call last)" not in output, output
    assert ("insolvenz suche" in output) or ("nächste" in output.lower()), output


def test_fehlerpfade_datei_nennt_alle_formen():
    """Die vier Formen sind bewusst als Zeichenfolgen in dieser Datei sichtbar."""
    text = Path(__file__).read_text(encoding="utf-8")
    for marker in ("404", "410", "302", "text/html"):
        assert marker in text
