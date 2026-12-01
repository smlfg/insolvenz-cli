"""Fachliche Zuordnungen: Bundesländer, Gegenstände, Daten."""

from __future__ import annotations

import datetime as _dt
import os
import re
from difflib import SequenceMatcher

from .errors import UsageError

BUNDESLAENDER: dict[str, str] = {
    "BW": "Baden-Württemberg",
    "BY": "Bayern",
    "BE": "Berlin",
    "BB": "Brandenburg",
    "HB": "Bremen",
    "HH": "Hamburg",
    "HE": "Hessen",
    "MV": "Mecklenburg-Vorpommern",
    "NI": "Niedersachsen",
    "NW": "Nordrhein-Westfalen",
    "RP": "Rheinland-Pfalz",
    "SL": "Saarland",
    "SN": "Sachsen",
    "ST": "Sachsen-Anhalt",
    "SH": "Schleswig-Holstein",
    "TH": "Thüringen",
}

_LAND_ALIASE = {
    "baden-wuerttemberg": "BW",
    "baden-wurttemberg": "BW",
    "baden-württemberg": "BW",
    "wuerttemberg": "BW",
    "wurttemberg": "BW",
    "bayern": "BY",
    "berlin": "BE",
    "brandenburg": "BB",
    "bremen": "HB",
    "hamburg": "HH",
    "hessen": "HE",
    "mecklenburg-vorpommern": "MV",
    "mecklenburg": "MV",
    "niedersachsen": "NI",
    "nordrhein-westfalen": "NW",
    "nordrheinwestfalen": "NW",
    "nrw": "NW",
    "rheinland-pfalz": "RP",
    "rheinlandpfalz": "RP",
    "saarland": "SL",
    "sachsen": "SN",
    "sachsen-anhalt": "ST",
    "sachsenanhalt": "ST",
    "schleswig-holstein": "SH",
    "schleswigholstein": "SH",
    "thueringen": "TH",
    "thüringen": "TH",
}

GEGENSTAENDE = {
    "eroeffnung": ("Eröffnungen", ["eröffnung", "eroeffnung"]),
    "abweisung": ("Abweisungen mangels Masse", ["abweisung", "mangels masse"]),
    "termine": ("Termine", ["termin"]),
    "verteilungsverzeichnis": (
        "Verteilungsverzeichnisse",
        ["verteilungsverzeichnis"],
    ),
    "entscheidungen": (
        "Entscheidungen im Verfahren",
        ["entscheidung"],
    ),
    "restschuldbefreiung": (
        "Restschuldbefreiung",
        ["restschuldbefreiung"],
    ),
    "sonstiges": ("Sonstiges", ["sonstiges"]),
    "alle": ("Alle Gegenstände", []),
}

_GEGENSTAND_ALIASE = {
    "eröffnung": "eroeffnung",
    "eroeffnung": "eroeffnung",
    "eröffnungen": "eroeffnung",
    "abweisung mangels masse": "abweisung",
    "abweisungen mangels masse": "abweisung",
    "termin": "termine",
    "verteilungsverzeichnisse": "verteilungsverzeichnis",
    "entscheidung": "entscheidungen",
    "entscheidungen im verfahren": "entscheidungen",
    "sonstige": "sonstiges",
}

WILDCARDS = ("*", "+", "%", "#")


def normalize(value: str) -> str:
    return re.sub(r"\s+", " ", (value or "").strip()).casefold()


def resolve_land(value: str | None) -> tuple[str, str] | None:
    """Liefert (Code, Anzeigename) oder None."""
    if value is None:
        return None
    raw = value.strip()
    if not raw:
        return None
    upper = raw.upper()
    if upper in BUNDESLAENDER:
        return upper, BUNDESLAENDER[upper]
    key = normalize(raw).replace(" ", "-")
    key2 = normalize(raw).replace(" ", "")
    code = _LAND_ALIASE.get(key) or _LAND_ALIASE.get(key2)
    if code:
        return code, BUNDESLAENDER[code]
    return None


def land_name(code: str | None) -> str:
    if not code or code == "NO_CODE":
        return "Alle Bundesländer"
    return BUNDESLAENDER.get(code, code)


def resolve_gegenstand(value: str | None) -> tuple[str, str, list[str]] | None:
    """Liefert (Schlüssel, Anzeigename, Suchwörter) oder None."""
    if value is None:
        return None
    key = normalize(value)
    key = _GEGENSTAND_ALIASE.get(key, key)
    if key in GEGENSTAENDE:
        name, words = GEGENSTAENDE[key]
        return key, name, words
    for candidate, (name, words) in GEGENSTAENDE.items():
        if key in candidate or candidate in key:
            return candidate, name, words
    return None


def has_wildcard(value: str) -> bool:
    return any(char in value for char in WILDCARDS)


def with_wildcard(value: str) -> str:
    if not value:
        return value
    if has_wildcard(value):
        return value
    return f"*{value}*"


def strip_wildcards(value: str) -> str:
    return value.strip().strip("".join(WILDCARDS)).strip()


def today() -> _dt.date:
    override = os.environ.get("INSOLVENZ_HEUTE", "").strip()
    if override:
        try:
            return _dt.date.fromisoformat(override)
        except ValueError:
            raise UsageError(
                f"INSOLVENZ_HEUTE ist kein gültiges Datum: {override!r}",
                "Format JJJJ-MM-TT verwenden, z. B. 2026-11-30",
            )
    return _dt.date.today()


def parse_iso_date(value: str, label: str) -> _dt.date:
    try:
        return _dt.date.fromisoformat(value.strip())
    except ValueError:
        raise UsageError(
            f"{label} ist kein gültiges Datum: {value!r}",
            "Datum im Format JJJJ-MM-TT angeben, z. B. 2026-11-30",
        )


def parse_portal_date(value: str) -> _dt.date | None:
    value = (value or "").strip()
    for fmt in ("%d.%m.%Y", "%Y-%m-%d"):
        try:
            return _dt.datetime.strptime(value, fmt).date()
        except ValueError:
            continue
    return None


def german_date(value: _dt.date) -> str:
    return value.strftime("%d.%m.%Y")


def iso_date(value: _dt.date) -> str:
    return value.isoformat()


def fuzzy_score(left: str, right: str) -> float:
    left_n = normalize(left)
    right_n = normalize(right)
    if not left_n or not right_n:
        return 0.0
    if left_n == right_n:
        return 1.0
    if left_n in right_n or right_n in left_n:
        return 0.95
    return SequenceMatcher(None, left_n, right_n).ratio()


def best_match(value: str, options: list[tuple[str, str]], threshold: float = 0.72):
    """Wählt aus (Wert, Anzeige)-Paaren den besten Namensmatch."""
    best = None
    best_score = 0.0
    for option_value, label in options:
        score = max(
            fuzzy_score(value, label),
            fuzzy_score(value, option_value),
        )
        if score > best_score:
            best = (option_value, label)
            best_score = score
    if best is not None and best_score >= threshold:
        return best
    return None


def normalize_aktenzeichen(value: str) -> str:
    return re.sub(r"[^0-9a-zäöüß]+", "", (value or "").casefold())


def parse_aktenzeichen(value: str) -> tuple[str, str, str, str] | None:
    match = re.match(
        r"^\s*([0-9]+[A-Za-z]?)\s+([A-Za-z]+)\s+([0-9]+)\s*/\s*([0-9]{2,4})\s*$",
        value,
    )
    if not match:
        return None
    return match.group(1), match.group(2).upper(), match.group(3), match.group(4)


def register_tokens(value: str) -> list[str]:
    return [
        token
        for token in re.split(r"[\s,;]+", normalize(value))
        if token
    ]
