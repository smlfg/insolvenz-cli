"""HTTP-Client für das öffentliche Insolvenzbekanntmachungsportal."""

from __future__ import annotations

import hashlib
import html as html_module
import http.cookiejar
import json
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass
from typing import Callable

from . import __version__, storage
from .errors import NetworkError, NotFoundError, UsageError
from .htmlparse import SearchForm, has_too_many_hits, parse_search_form

DEFAULT_BASE_URL = "https://neu.insolvenzbekanntmachungen.de"
USER_AGENT = (
    f"insolvenz-cli/{__version__} "
    "(+https://github.com/smlfg/insolvenz-cli)"
)
SEARCH_PATH = "/ap/suche.jsf"
_AJAX_HEADERS = {
    "Faces-Request": "partial/ajax",
    "X-Requested-With": "XMLHttpRequest",
    "Accept": "application/xml, text/xml, */*; q=0.01",
}
_TOO_MANY_MESSAGE = (
    "Portal meldet zu viele Treffer (über 1000) – Ergebnis wäre unvollständig"
)
_TOO_MANY_HINT = (
    "Suche einschränken, z. B. mit --sitz, --gericht, einem Namen "
    "oder weniger --tage"
)


def _reject_too_many_hits(text: str) -> None:
    if has_too_many_hits(text):
        raise UsageError(_TOO_MANY_MESSAGE, _TOO_MANY_HINT)


@dataclass
class Response:
    status: int
    content_type: str
    body: bytes
    url: str

    def text(self) -> str:
        match = re.search(r"charset=([\w.-]+)", self.content_type, re.I)
        charset = match.group(1) if match else "utf-8"
        try:
            return self.body.decode(charset, "replace")
        except LookupError:
            return self.body.decode("utf-8", "replace")


def _is_local(url: str) -> bool:
    host = urllib.parse.urlsplit(url).hostname or ""
    return host in {"127.0.0.1", "localhost", "::1"}


class PortalClient:
    def __init__(self, base_url: str | None = None):
        raw = (base_url or "").strip()
        if not raw:
            raw = DEFAULT_BASE_URL
        parsed = urllib.parse.urlsplit(raw)
        if parsed.scheme not in ("http", "https") or not parsed.netloc:
            raise UsageError(
                f"Basis-URL ist ungültig: {raw!r}",
                "INSOLVENZ_BASE_URL auf http(s)://… setzen",
            )
        self.base_url = raw.rstrip("/")
        self._cookies = http.cookiejar.CookieJar()
        self._opener = urllib.request.build_opener(
            urllib.request.HTTPCookieProcessor(self._cookies)
        )
        self._last_request = 0.0

    def _throttle(self, url: str) -> None:
        if _is_local(url):
            return
        now = time.monotonic()
        wait = 1.0 - (now - self._last_request)
        if self._last_request and wait > 0:
            time.sleep(wait)
        self._last_request = time.monotonic()

    def request(
        self,
        method: str,
        url: str,
        fields: dict[str, str] | None = None,
        extra_headers: dict[str, str] | None = None,
    ) -> Response:
        data = None
        headers = {"User-Agent": USER_AGENT, "Accept": "*/*"}
        if extra_headers:
            headers.update(extra_headers)
        if fields is not None:
            data = urllib.parse.urlencode(fields).encode("utf-8")
            headers["Content-Type"] = "application/x-www-form-urlencoded"
        request = urllib.request.Request(
            url, data=data, method=method.upper(), headers=headers
        )
        self._throttle(url)
        try:
            with self._opener.open(request, timeout=20) as response:
                return Response(
                    status=response.status,
                    content_type=response.headers.get("Content-Type", ""),
                    body=response.read(),
                    url=response.geturl(),
                )
        except urllib.error.HTTPError as exc:
            return Response(
                status=exc.code,
                content_type=exc.headers.get("Content-Type", ""),
                body=exc.read() if exc.fp is not None else b"",
                url=url,
            )
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            reason = getattr(exc, "reason", exc)
            raise NetworkError(
                f"Portal nicht erreichbar: {reason}",
                "Internetverbindung prüfen und später erneut versuchen",
            )

    def fetch_search_form(self) -> SearchForm:
        url = self.base_url + SEARCH_PATH
        response = self.request("GET", url)
        if response.status != 200:
            raise NetworkError(
                f"Suchmaske konnte nicht geladen werden (HTTP {response.status})",
                "Später erneut versuchen oder INSOLVENZ_BASE_URL prüfen",
            )
        form = parse_search_form(response.text())
        if form is None:
            raise NetworkError(
                "Suchformular wurde auf der Portalseite nicht gefunden",
                "Später erneut versuchen; das Portal hat sich möglicherweise geändert",
            )
        form.action = urllib.parse.urljoin(url, form.action or SEARCH_PATH)
        return form

    def submit_search(self, form: SearchForm) -> str:
        cache_key = self._cache_key(form)
        cached = storage.cache_read(cache_key)
        if cached is not None:
            _reject_too_many_hits(cached)
            return cached
        response = self.request("POST", form.action, form.fields)
        if response.status >= 500:
            raise NetworkError(
                f"Portal meldet Serverfehler (HTTP {response.status})",
                "Später erneut versuchen",
            )
        if response.status in (403, 401):
            raise NetworkError(
                f"Portal verweigert die Anfrage (HTTP {response.status})",
                "Suchkriterien prüfen und später erneut versuchen",
            )
        if response.status != 200:
            raise NetworkError(
                f"Suche fehlgeschlagen (HTTP {response.status})",
                "Suchkriterien prüfen und später erneut versuchen",
            )
        if "html" not in response.content_type.casefold():
            raise NetworkError(
                "Portal lieferte keine HTML-Ergebnisseite",
                "Später erneut versuchen; das Portal hat sich möglicherweise geändert",
            )
        text = response.text()
        _reject_too_many_hits(text)
        storage.cache_write(cache_key, text)
        return text

    def _cache_key(self, form: SearchForm) -> str:
        payload = json.dumps(
            {"base": self.base_url, "action": form.action, "fields": form.fields},
            sort_keys=True,
            ensure_ascii=False,
        )
        return hashlib.sha256(payload.encode("utf-8")).hexdigest()

    def fetch_page(self, url: str) -> str:
        response = self.request("GET", url)
        if response.status >= 500:
            raise NetworkError(
                f"Portal meldet Serverfehler (HTTP {response.status})",
                "Später erneut versuchen",
            )
        if response.status != 200:
            raise NetworkError(
                f"Folgeseite nicht abrufbar (HTTP {response.status})",
                "Suche ohne Folgeseite wiederholen",
            )
        text = response.text()
        _reject_too_many_hits(text)
        return text

    def load_courts(
        self, form: SearchForm, land_code: str | None
    ) -> list[tuple[str, str]]:
        from .htmlparse import parse_select_options

        land_name = form.select_name("bundesland")
        if land_name is not None and land_code:
            form.fields[land_name] = land_code
        current = form.select_options("insolvenzgericht")
        source = land_name
        if source is None:
            return current

        fields = dict(form.fields)
        fields.update(
            {
                "jakarta.faces.partial.ajax": "true",
                "jakarta.faces.source": source,
                "jakarta.faces.partial.execute": source,
                "jakarta.faces.partial.render": "frm_suche:lsi_insolvenzgerichte",
                "jakarta.faces.partial.event": "valueChange",
                "jakarta.faces.behavior.event": "valueChange",
            }
        )
        response = self.request("POST", form.action, fields, _AJAX_HEADERS)
        if response.status != 200 or "xml" not in response.content_type.casefold():
            return current
        name, options = parse_select_options(response.text(), "insolvenzgericht")
        if not options:
            return current
        if name:
            form.selects[name] = options
            form.fields[name] = options[0][0]
        return options

    def fetch_detail(
        self,
        action: str,
        fields: dict[str, str],
        source: str | None = None,
    ) -> str:
        fields = dict(fields)
        if source:
            fields.setdefault("jakarta.faces.partial.ajax", "true")
            fields.setdefault("jakarta.faces.source", source)
            fields.setdefault("jakarta.faces.partial.execute", source)
            fields.setdefault(
                "jakarta.faces.partial.render", "msgs frm_text:ihd_text"
            )
            fields.setdefault("jakarta.faces.partial.event", "click")
            fields.setdefault("jakarta.faces.behavior.event", "click")
        url = urllib.parse.urljoin(self.base_url + "/", action or "/ap/ergebnis.jsf")
        response = self.request("POST", url, fields, _AJAX_HEADERS)
        if response.status in (404, 410):
            raise NotFoundError(
                "Bekanntmachung nicht gefunden",
                "mit `insolvenz suche …` erneut suchen",
            )
        if response.status in (301, 302, 303, 307, 308):
            raise NotFoundError(
                "Bekanntmachung nicht gefunden",
                "mit `insolvenz suche …` erneut suchen",
            )
        if response.status >= 500:
            raise NetworkError(
                f"Portal meldet Serverfehler (HTTP {response.status})",
                "Später erneut versuchen",
            )
        if response.status != 200:
            raise NotFoundError(
                "Bekanntmachung nicht gefunden",
                "mit `insolvenz suche …` erneut suchen",
            )
        ctype = response.content_type.casefold()
        if "xml" not in ctype:
            raise NotFoundError(
                "Bekanntmachung nicht gefunden",
                "mit `insolvenz suche …` erneut suchen",
            )
        text = extract_detail_text(response.text())
        if not text.strip():
            raise NotFoundError(
                "Bekanntmachung nicht gefunden",
                "mit `insolvenz suche …` erneut suchen",
            )
        return text


def extract_detail_text(body: str) -> str:
    match = re.search(
        r'<update[^>]+id="frm_text:ihd_text"[^>]*>\s*<!\[CDATA\[(.*?)\]\]>\s*</update>',
        body,
        re.S,
    )
    fragment = match.group(1) if match else body
    tag = re.search(r"<input\b[^>]*frm_text:ihd_text[^>]*>", fragment, re.S)
    if tag is None:
        return ""
    value = re.search(r'value\s*=\s*"([^"]*)"', tag.group(0), re.S)
    if value is None:
        value = re.search(r"value\s*=\s*'([^']*)'", tag.group(0), re.S)
    if value is None:
        return ""
    return html_module.unescape(value.group(1))


def search_pages(
    client: PortalClient,
    form: SearchForm,
    match: Callable[[dict], bool],
    limit: int,
) -> list[dict]:
    """Sucht, filtert clientseitig, dedupliziert und lädt Folgeseiten nach."""
    from .htmlparse import parse_results
    from .search import dedupe_key, normalize_row

    first = client.submit_search(form)
    rows, next_href = parse_results(first)
    matched: list[dict] = []
    seen: set[tuple] = set()
    visited: set[str] = set()

    def consume(page_rows: list[dict]) -> None:
        for row in page_rows:
            item = normalize_row(row)
            if not match(item):
                continue
            key = dedupe_key(item)
            if key in seen:
                continue
            seen.add(key)
            matched.append(item)

    consume(rows)
    while next_href and len(matched) < limit:
        url = urllib.parse.urljoin(form.action, next_href)
        if url in visited:
            break
        visited.add(url)
        page = client.fetch_page(url)
        rows, next_href = parse_results(page)
        consume(rows)

    matched.sort(key=lambda item: (item["datum"], item["schuldner"]), reverse=True)
    return matched[:limit]
