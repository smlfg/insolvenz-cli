"""Kleine HTML-Parser für Suchformular und Ergebnisliste (Standardbibliothek)."""

from __future__ import annotations

import html as html_module
import re
from dataclasses import dataclass, field
from html.parser import HTMLParser

_FIELD_ALIASES = {
    "otx_datum": "datum",
    "otx_azakt": "aktenzeichen",
    "otx_gericht": "gericht",
    "otx_schuldner": "schuldner",
    "otx_sitz": "sitz",
    "otx_register": "register",
}


@dataclass
class SearchForm:
    action: str = ""
    method: str = "post"
    fields: dict[str, str] = field(default_factory=dict)
    selects: dict[str, list[tuple[str, str]]] = field(default_factory=dict)

    def input_name(self, needle: str) -> str | None:
        needle = needle.casefold()
        for name in self.fields:
            if needle in name.casefold():
                return name
        return None

    def select_name(self, needle: str) -> str | None:
        needle = needle.casefold()
        for name in self.selects:
            if needle in name.casefold():
                return name
        return None

    def select_options(self, needle: str) -> list[tuple[str, str]]:
        name = self.select_name(needle)
        return self.selects.get(name, []) if name else []

    def set(self, needle: str, value: str) -> bool:
        name = self.input_name(needle)
        if name is None:
            return False
        self.fields[name] = value
        return True

    def choose(self, needle: str, value: str) -> bool:
        name = self.select_name(needle)
        if name is None:
            return False
        self.fields[name] = value
        return True


class _FormParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.form: SearchForm | None = None
        self.in_form = False
        self.select_name: str | None = None
        self.options: list[tuple[str, str]] = []
        self.option_value = ""
        self.option_label: list[str] = []
        self.option_selected = False
        self.option_first: str | None = None
        self.option_selected_value: str | None = None
        self.in_option = False

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "form":
            ident = (a.get("id") or a.get("name") or "").casefold()
            if self.form is None and "frm_suche" in ident:
                self.in_form = True
                self.form = SearchForm(
                    action=a.get("action") or "",
                    method=(a.get("method") or "post").lower(),
                )
            return
        if not self.in_form or self.form is None:
            return
        if tag == "input":
            name = a.get("name")
            if not name or "disabled" in a:
                return
            typ = (a.get("type") or "text").lower()
            value = a.get("value")
            if typ in ("checkbox", "radio"):
                if "checked" in a:
                    self.form.fields[name] = value if value is not None else "on"
                return
            if typ in ("submit",):
                self.form.fields[name] = value if value is not None else ""
                return
            if typ in ("reset", "button", "file"):
                return
            if typ == "image":
                self.form.fields[name] = value if value is not None else "1"
                return
            self.form.fields[name] = value if value is not None else ""
        elif tag == "select":
            name = a.get("name")
            if not name or "disabled" in a:
                return
            self.select_name = name
            self.options = []
            self.option_first = None
            self.option_selected_value = None
        elif tag == "option" and self.select_name is not None:
            self.in_option = True
            self.option_value = a.get("value") or ""
            self.option_label = []
            self.option_selected = "selected" in a
            if self.option_first is None:
                self.option_first = self.option_value

    def handle_data(self, data):
        if self.in_option:
            self.option_label.append(data)

    def handle_endtag(self, tag):
        if tag == "option" and self.select_name is not None and self.in_option:
            label = " ".join("".join(self.option_label).split())
            self.options.append((self.option_value, label))
            if self.option_selected:
                self.option_selected_value = self.option_value
            self.in_option = False
        elif tag == "select" and self.select_name is not None:
            if self.form is not None:
                chosen = self.option_selected_value
                if chosen is None:
                    chosen = self.option_first if self.option_first is not None else ""
                self.form.fields[self.select_name] = chosen
                self.form.selects[self.select_name] = list(self.options)
            self.select_name = None
            self.options = []
        elif tag == "form" and self.in_form:
            self.in_form = False


def parse_search_form(html: str) -> SearchForm | None:
    parser = _FormParser()
    parser.feed(html)
    parser.close()
    return parser.form


class _ResultParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.rows: list[dict] = []
        self.next_href: str | None = None
        self.in_table = False
        self.row: dict | None = None
        self.field: str | None = None
        self.buffer: list[str] = []
        self.detail: dict | None = None
        self.in_anchor = False
        self.anchor_href = ""
        self.anchor_rel = ""
        self.anchor_text: list[str] = []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "table":
            ident = (a.get("id") or "").casefold()
            if ident == "tbl_ergebnis":
                self.in_table = True
            return
        if tag == "a":
            self.in_anchor = True
            self.anchor_href = a.get("href") or ""
            self.anchor_rel = (a.get("rel") or "").casefold()
            self.anchor_text = []
            return
        if tag == "tr" and self.in_table:
            self.row = {}
            return
        if tag == "span" and self.in_table and self.row is not None:
            ident = a.get("id") or ""
            tail = ident.rsplit(":", 1)[-1].casefold()
            key = _FIELD_ALIASES.get(tail)
            if key:
                self.field = key
                self.buffer = []
            return
        if tag == "form" and self.in_table and self.row is not None:
            ident = (a.get("id") or a.get("name") or "").casefold()
            if "frm_detail" in ident:
                self.detail = {
                    "action": a.get("action") or "",
                    "fields": {},
                }
            return
        if tag == "input" and self.detail is not None:
            name = a.get("name")
            if not name:
                return
            typ = (a.get("type") or "text").lower()
            if typ == "hidden":
                self.detail["fields"][name] = a.get("value") or ""
            elif typ == "image":
                self.detail["image"] = name
                self.detail["fields"][name + ".x"] = "1"
                self.detail["fields"][name + ".y"] = "1"

    def handle_data(self, data):
        if self.in_anchor:
            self.anchor_text.append(data)
        if self.field is not None:
            self.buffer.append(data)

    def handle_endtag(self, tag):
        if tag == "a" and self.in_anchor:
            text = " ".join("".join(self.anchor_text).split()).casefold()
            if self.anchor_rel == "next" or "nächste seite" in text or "naechste seite" in text:
                if self.anchor_href:
                    self.next_href = self.anchor_href
            self.in_anchor = False
            return
        if tag == "span" and self.field is not None and self.row is not None:
            self.row[self.field] = " ".join("".join(self.buffer).split())
            self.field = None
            self.buffer = []
            return
        if tag == "form" and self.detail is not None:
            if self.row is not None:
                self.row["detail"] = self.detail
            self.detail = None
            return
        if tag == "tr" and self.in_table and self.row is not None:
            if any(key in self.row for key in _FIELD_ALIASES.values()):
                self.rows.append(self.row)
            self.row = None
            return
        if tag == "table" and self.in_table:
            self.in_table = False


def parse_results(html: str) -> tuple[list[dict], str | None]:
    parser = _ResultParser()
    parser.feed(html)
    parser.close()
    return parser.rows, parser.next_href


def has_too_many_hits(html: str) -> bool:
    """True, wenn die Ergebnisseite die Meldung „zu viele Treffer“ enthält.

    Das Portal liefert in diesem Fall keine Tabellenzeilen und keine leere
    Trefferliste, sondern einen Hinweis, dass die Suche auf 1000 Treffer
    begrenzt wurde. Ein solches Ergebnis ist unvollständig.
    """
    if re.search(r"""id\s*=\s*["']\s*otx_zuVieleTreffer\b""", html, re.I):
        return True
    text = html_module.unescape(re.sub(r"<[^>]+>", " ", html))
    text = " ".join(text.split())
    return re.search(r"zu\s+viele\s+Treffer", text, re.I) is not None


def parse_select_options(
    html: str, needle: str
) -> tuple[str | None, list[tuple[str, str]]]:
    """Liest ein Select aus einer JSF-Ajax-Antwort (CDATA-Fragment)."""
    import html as _html
    import re

    select = re.search(
        r"<select\b[^>]*name=\"([^\"]*)\"[^>]*>(.*?)</select>",
        html,
        re.S | re.I,
    )
    if select is None:
        return None, []
    name = select.group(1)
    if needle.casefold() not in name.casefold():
        return None, []
    options: list[tuple[str, str]] = []
    for value, label in re.findall(
        r"<option\b[^>]*value=\"([^\"]*)\"[^>]*>(.*?)</option>",
        select.group(2),
        re.S | re.I,
    ):
        text = re.sub(r"<[^>]+>", "", label)
        options.append((_html.unescape(value), " ".join(_html.unescape(text).split())))
    return name, options
