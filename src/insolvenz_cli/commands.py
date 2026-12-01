"""Unterkommandos und Text-/JSON-Ausgabe."""

from __future__ import annotations

import datetime as _dt
import hashlib
import json
import os
import sys

from .client import PortalClient, search_pages
from .domain import (
    BUNDESLAENDER,
    german_date,
    normalize,
    parse_iso_date,
    resolve_land,
    today,
)
from .errors import NotFoundError, UsageError
from .search import (
    Criteria,
    apply_criteria,
    criteria_json,
    dedupe_key,
    make_matcher,
    prepare_criteria,
)
from .storage import load_config, load_state, save_config, save_state


def _json_mode(args) -> bool:
    return bool(getattr(args, "json", False)) or not sys.stdout.isatty()


def _emit_json(data: dict) -> int:
    print(json.dumps(data, ensure_ascii=False))
    return 0


def _client() -> PortalClient:
    return PortalClient(os.environ.get("INSOLVENZ_BASE_URL"))


def _public_row(item: dict, number: int) -> dict:
    return {
        "nummer": number,
        "datum": item["datum"],
        "aktenzeichen": item["aktenzeichen"],
        "gericht": item["gericht"],
        "schuldner": item["schuldner"],
        "sitz": item["sitz"],
        "register": item["register"],
    }


def _register_display(value: str) -> str:
    return value.replace(", ", " ").strip()


def _search_header(crit: Criteria) -> str:
    parts: list[str] = []
    if crit.name:
        parts.append(f"Firma/Name „{crit.name}“ (Wildcard *)")
    if crit.sitz:
        parts.append(f"Sitz/Wohnsitz „{crit.sitz}“ (Wildcard *)")
    if crit.land_name:
        parts.append(crit.land_name)
    if crit.gericht:
        parts.append(f"Gericht „{crit.gericht}“")
    if crit.gegenstand_name:
        parts.append(f"Gegenstand „{crit.gegenstand_name}“")
    if crit.aktenzeichen:
        parts.append(f"Aktenzeichen „{crit.aktenzeichen}“")
    if crit.register:
        parts.append(f"Register „{crit.register}“")
    parts.append(f"{german_date(crit.von)}–{german_date(crit.bis)}")
    return "Suche: " + ", ".join(parts)


def _store_last_search(crit: Criteria, treffer: list[dict]) -> None:
    state = load_state()
    state["last_search"] = {
        "kriterien": criteria_json(crit),
        "treffer": treffer,
    }
    save_state(state)


def cmd_suche(args) -> int:
    config = load_config()
    crit = prepare_criteria(args, config)
    client = _client()
    form = client.fetch_search_form()
    apply_criteria(
        form, crit, court_loader=lambda code: client.load_courts(form, code)
    )
    treffer = search_pages(client, form, make_matcher(crit), crit.limit)
    _store_last_search(crit, treffer)

    if _json_mode(args):
        return _emit_json(
            {
                "kommando": "suche",
                "kriterien": criteria_json(crit),
                "anzahl": len(treffer),
                "treffer": [
                    _public_row(item, number)
                    for number, item in enumerate(treffer, start=1)
                ],
            }
        )

    print(_search_header(crit))
    if not treffer:
        print("Keine Bekanntmachungen.")
        return 0
    for number, item in enumerate(treffer, start=1):
        register = _register_display(item["register"])
        extra = item["sitz"]
        if register:
            extra = f"{extra}, {register}" if extra else register
        suffix = f" ({extra})" if extra else ""
        print(
            f"{number}) {item['datum_anzeige']}  {item['aktenzeichen']}  "
            f"{item['gericht']}  {item['schuldner']}{suffix}"
        )
    if len(treffer) == 1:
        print(f"1 Bekanntmachung. Text anzeigen: insolvenz zeige 1")
    else:
        print(
            f"{len(treffer)} Bekanntmachungen. Text anzeigen: insolvenz zeige 1"
        )
    return 0


def cmd_zeige(args) -> int:
    referenz = (args.referenz or "").strip()
    if not referenz:
        raise UsageError(
            "Referenz fehlt",
            "Nummer aus der letzten Suche oder Aktenzeichen angeben, z. B. `insolvenz zeige 1`",
        )

    config = load_config()
    candidates: list[dict] = []

    if referenz.isdigit():
        state = load_state()
        last = state.get("last_search")
        if not isinstance(last, dict):
            raise NotFoundError(
                "Bekanntmachung nicht gefunden: keine letzte Suche vorhanden",
                'zuerst `insolvenz suche "Firma" --land bw --tage 7` ausführen',
            )
        treffer = last.get("treffer") or []
        index = int(referenz)
        if not treffer:
            raise NotFoundError(
                "Bekanntmachung nicht gefunden: letzte Suche enthielt keine Treffer",
                'mit anderen Kriterien erneut suchen, z. B. `insolvenz suche "Firma" --land bw --tage 14`',
            )
        if index < 1 or index > len(treffer):
            raise NotFoundError(
                f"Treffer {index} nicht gefunden",
                f"eine Nummer zwischen 1 und {len(treffer)} wählen",
            )
        stored = treffer[index - 1]
        az = (stored.get("aktenzeichen") or "").strip()
        if not az:
            raise NotFoundError(
                "Bekanntmachung nicht gefunden: Aktenzeichen fehlt",
                "mit `insolvenz suche …` erneut suchen",
            )
        kriterien = last.get("kriterien") or {}
        try:
            von = parse_iso_date(kriterien.get("von", ""), "gespeicherter Zeitraum")
            bis = parse_iso_date(kriterien.get("bis", ""), "gespeicherter Zeitraum")
        except (TypeError, ValueError, UsageError):
            von = today() - _dt.timedelta(days=14)
            bis = today()
        crit = Criteria(
            name=None,
            sitz=None,
            land_code=kriterien.get("land"),
            land_name=None,
            gericht=None,
            gegenstand_key=None,
            gegenstand_name=None,
            aktenzeichen=az,
            register=None,
            von=von,
            bis=bis,
            limit=50,
        )
        client = _client()
        form = client.fetch_search_form()
        apply_criteria(form, crit)
        found = search_pages(client, form, make_matcher(crit), crit.limit)
        wanted = dedupe_key(stored)
        candidates = [item for item in found if dedupe_key(item) == wanted] or found
        if not candidates:
            raise NotFoundError(
                "Bekanntmachung nicht gefunden",
                f'insolvenz suche "{az}"',
            )
        title_referenz = referenz
    else:
        now = today()
        crit = Criteria(
            name=None,
            sitz=None,
            land_code=None,
            land_name=None,
            gericht=None,
            gegenstand_key=None,
            gegenstand_name=None,
            aktenzeichen=referenz,
            register=None,
            von=now - _dt.timedelta(days=365 * 20),
            bis=now,
            limit=50,
        )
        client = _client()
        form = client.fetch_search_form()
        apply_criteria(form, crit)
        candidates = search_pages(client, form, make_matcher(crit), crit.limit)
        title_referenz = referenz

    if not candidates:
        raise NotFoundError(
            "Bekanntmachung nicht gefunden",
            f'insolvenz suche "{referenz}"',
        )

    if len(candidates) > 1:
        if getattr(args, "erster", False):
            candidate = candidates[0]
        elif sys.stdout.isatty():
            candidate = _choose_candidate(candidates)
            if candidate is None:
                return 2
        else:
            _print_candidate_list(candidates, args)
            return 2
    else:
        candidate = candidates[0]

    detail = candidate.get("detail") or {}
    text = client.fetch_detail(
        detail.get("action"),
        detail.get("fields") or {},
        source=detail.get("source"),
    )

    if _json_mode(args):
        return _emit_json(
            {
                "kommando": "zeige",
                "referenz": title_referenz,
                "treffer": _public_row(candidate, 1),
                "text": text,
            }
        )

    datum = candidate.get("datum_anzeige") or candidate.get("datum")
    print(
        f"{datum} · {candidate['aktenzeichen']} · "
        f"Insolvenzgericht {candidate['gericht']}"
    )
    register = _register_display(candidate["register"])
    sitz = candidate["sitz"]
    if register and sitz:
        print(f"{candidate['schuldner']}, {sitz} ({register})")
    elif register:
        print(f"{candidate['schuldner']} ({register})")
    elif sitz:
        print(f"{candidate['schuldner']}, {sitz}")
    else:
        print(candidate["schuldner"])
    body_lines = [
        line.rstrip()
        for line in text.splitlines()
        if line.strip() not in {"", "|"}
    ]
    if body_lines:
        print("\n".join(body_lines))
    return 0


def _choose_candidate(candidates: list[dict]):
    _print_candidate_list(candidates, None)
    try:
        answer = input("Nummer wählen: ")
    except (EOFError, KeyboardInterrupt):
        print("\nAbgebrochen, nichts angezeigt.")
        return None
    try:
        index = int(answer)
    except ValueError:
        print("Ungültige Auswahl.")
        return None
    if not 1 <= index <= len(candidates):
        print("Ungültige Auswahl.")
        return None
    return candidates[index - 1]


def _print_candidate_list(candidates: list[dict], args) -> None:
    if args is not None and _json_mode(args):
        print(
            json.dumps(
                {
                    "kommando": "zeige",
                    "mehrdeutig": True,
                    "anzahl": len(candidates),
                    "treffer": [
                        _public_row(item, number)
                        for number, item in enumerate(candidates, start=1)
                    ],
                    "hinweis": "mit --erster den ersten Treffer wählen",
                },
                ensure_ascii=False,
            )
        )
        return
    print("Mehrere Bekanntmachungen gefunden, bitte auswählen:")
    for number, item in enumerate(candidates, start=1):
        print(
            f"{number}) {item['datum_anzeige']}  {item['aktenzeichen']}  "
            f"{item['gericht']}  {item['schuldner']}"
        )


def cmd_gerichte(args) -> int:
    config = load_config()
    land_value = getattr(args, "land", None) or config.get("land")
    resolved = resolve_land(land_value)
    if resolved is None:
        if land_value:
            codes = ", ".join(BUNDESLAENDER)
            raise UsageError(
                f"Unbekanntes Bundesland: {land_value!r}",
                f"Kürzel oder Name verwenden, z. B. bw oder Bayern ({codes})",
            )
        raise UsageError(
            "Kein Bundesland angegeben",
            "`--land bw` angeben oder dauerhaft `insolvenz config land bw` setzen",
        )
    code, label = resolved

    client = _client()
    form = client.fetch_search_form()
    options = client.load_courts(form, code)
    courts = sorted(
        {
            label.strip()
            for value, label in options
            if label.strip() and value != "NO_CODE" and "alle" not in label.casefold()
        },
        key=lambda value: normalize(value),
    )

    if _json_mode(args):
        return _emit_json(
            {
                "kommando": "gerichte",
                "land": code,
                "land_name": label,
                "anzahl": len(courts),
                "gerichte": courts,
            }
        )

    print(f"Insolvenzgerichte in {label}:")
    for court in courts:
        print(court)
    return 0


def cmd_watch(args) -> int:
    action = getattr(args, "watch_action", None)
    if action == "add":
        return _watch_add(args)
    if action == "list":
        return _watch_list(args)
    if action == "remove":
        return _watch_remove(args)
    return _watch_check(args)


def _watch_add(args) -> int:
    name = (getattr(args, "name", None) or "").strip()
    if not name:
        raise UsageError("Name fehlt", 'z. B. `insolvenz watch add "Muster GmbH"`')
    sitz = (getattr(args, "sitz", None) or "").strip() or None
    land_code = None
    if getattr(args, "land", None):
        resolved = resolve_land(args.land)
        if resolved is None:
            codes = ", ".join(BUNDESLAENDER)
            raise UsageError(
                f"Unbekanntes Bundesland: {args.land!r}",
                f"Kürzel oder Name verwenden, z. B. bw oder Bayern ({codes})",
            )
        land_code = resolved[0]

    state = load_state()
    entries = state["watch"]
    for entry in entries:
        if normalize(entry.get("name", "")) == normalize(name) and normalize(
            entry.get("sitz") or ""
        ) == normalize(sitz or ""):
            if _json_mode(args):
                return _emit_json(
                    {"kommando": "watch", "aktion": "add", "vorhanden": True, "eintrag": entry}
                )
            print(f"Watchlist-Eintrag bereits vorhanden: {name}")
            return 0

    entry = {"name": name, "sitz": sitz, "land": land_code, "seen": []}
    entries.append(entry)
    save_state(state)

    if _json_mode(args):
        return _emit_json(
            {"kommando": "watch", "aktion": "add", "vorhanden": False, "eintrag": entry}
        )
    suffix = f" (Sitz {sitz})" if sitz else ""
    print(f"Watchlist-Eintrag gespeichert: {name}{suffix}")
    return 0


def _watch_list(args) -> int:
    state = load_state()
    entries = state["watch"]
    if _json_mode(args):
        return _emit_json(
            {
                "kommando": "watch",
                "aktion": "list",
                "anzahl": len(entries),
                "eintraege": [
                    {"nummer": number, **_public_entry(entry)}
                    for number, entry in enumerate(entries, start=1)
                ],
            }
        )
    if not entries:
        print("Die Watchlist ist leer. Eintrag anlegen: insolvenz watch add \"Muster GmbH\"")
        return 0
    for number, entry in enumerate(entries, start=1):
        suffix = f" (Sitz {entry['sitz']})" if entry.get("sitz") else ""
        print(f"{number}) {entry['name']}{suffix}")
    return 0


def _public_entry(entry: dict) -> dict:
    return {
        "name": entry.get("name"),
        "sitz": entry.get("sitz"),
        "land": entry.get("land"),
    }


def _watch_remove(args) -> int:
    name = (getattr(args, "name", None) or "").strip()
    if not name:
        raise UsageError("Name fehlt", 'z. B. `insolvenz watch remove "Muster GmbH"`')
    state = load_state()
    before = len(state["watch"])
    state["watch"] = [
        entry
        for entry in state["watch"]
        if normalize(entry.get("name", "")) != normalize(name)
    ]
    removed = before - len(state["watch"])
    save_state(state)
    if _json_mode(args):
        return _emit_json(
            {"kommando": "watch", "aktion": "remove", "entfernt": removed}
        )
    if removed:
        print(f"Watchlist-Eintrag entfernt: {name}")
    else:
        print(f"Kein Watchlist-Eintrag gefunden: {name}")
    return 0


def _watch_check(args) -> int:
    state = load_state()
    entries = state["watch"]
    today_date = today()
    von = today_date - _dt.timedelta(days=13)
    bis = today_date
    range_text = f"{german_date(von)}–{german_date(bis)}"

    if not entries:
        if _json_mode(args):
            return _emit_json(
                {
                    "kommando": "watch",
                    "aktion": "check",
                    "anzahl": len(entries),
                    "neu": [],
                    "hinweis": "Watchlist ist leer",
                }
            )
        print(
            f"Prüfe 0 Watchlist-Einträge (letzte 14 Tage, {range_text}) ..."
        )
        print("Die Watchlist ist leer. Eintrag anlegen: insolvenz watch add \"Muster GmbH\"")
        return 0

    if not _json_mode(args):
        wort = "Eintrag" if len(entries) == 1 else "Einträge"
        print(f"Prüfe {len(entries)} Watchlist-{wort} (letzte 14 Tage, {range_text}) ...")

    client = _client()
    neu: list[dict] = []
    for entry in entries:
        land_code = entry.get("land")
        crit = Criteria(
            name=entry.get("name"),
            sitz=entry.get("sitz"),
            land_code=land_code,
            land_name=None,
            gericht=None,
            gegenstand_key=None,
            gegenstand_name=None,
            aktenzeichen=None,
            register=None,
            von=von,
            bis=bis,
            limit=50,
        )
        form = client.fetch_search_form()
        apply_criteria(form, crit)
        treffer = search_pages(client, form, make_matcher(crit), crit.limit)
        seen = set(entry.get("seen") or [])
        for item in treffer:
            key = _watch_key(item)
            if key in seen:
                continue
            seen.add(key)
            item = dict(item)
            item["watch"] = entry.get("name")
            neu.append(item)
        entry["seen"] = sorted(seen)

    save_state(state)

    if _json_mode(args):
        return _emit_json(
            {
                "kommando": "watch",
                "aktion": "check",
                "anzahl": len(neu),
                "von": von.isoformat(),
                "bis": bis.isoformat(),
                "neu": [
                    _public_row(item, number)
                    for number, item in enumerate(neu, start=1)
                ],
            }
        )

    if not neu:
        print("Keine neuen Bekanntmachungen.")
        return 0
    for item in neu:
        print(
            f"NEU: {item['datum_anzeige']}  {item['aktenzeichen']}  "
            f"{item['gericht']}  {item['schuldner']}"
        )
    if len(neu) == 1:
        print("1 neue Bekanntmachung.")
    else:
        print(f"{len(neu)} neue Bekanntmachungen.")
    return 0


def _watch_key(item: dict) -> str:
    payload = "|".join(
        [
            item.get("datum", ""),
            item.get("aktenzeichen", ""),
            item.get("gericht", ""),
            item.get("schuldner", ""),
            item.get("sitz", ""),
        ]
    )
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def cmd_config(args) -> int:
    config = load_config()
    bereich = getattr(args, "bereich", None)
    wert = getattr(args, "wert", None)

    if bereich is None:
        if _json_mode(args):
            return _emit_json({"kommando": "config", **config})
        if not config:
            print("Keine Konfiguration gesetzt. Beispiel: insolvenz config land bw")
            return 0
        land_code = config.get("land")
        if land_code:
            print(f"Standard-Bundesland: {land_code} ({BUNDESLAENDER.get(land_code, land_code)})")
        return 0

    if bereich != "land":
        raise UsageError(
            f"Unbekannter Konfigurationsbereich: {bereich!r}",
            "verfügbar ist `insolvenz config land [LAND]`",
        )

    if wert is None:
        land_code = config.get("land")
        if _json_mode(args):
            return _emit_json({"kommando": "config", "land": land_code})
        if land_code:
            print(f"{land_code} ({BUNDESLAENDER.get(land_code, land_code)})")
        else:
            print("Kein Standard-Bundesland gesetzt.")
        return 0

    resolved = resolve_land(wert)
    if resolved is None:
        codes = ", ".join(BUNDESLAENDER)
        raise UsageError(
            f"Unbekanntes Bundesland: {wert!r}",
            f"Kürzel oder Name verwenden, z. B. bw oder Bayern ({codes})",
        )
    code, label = resolved
    config["land"] = code
    save_config(config)
    if _json_mode(args):
        return _emit_json({"kommando": "config", "land": code, "land_name": label})
    print(f"Standard-Bundesland gespeichert: {code} ({label})")
    return 0
