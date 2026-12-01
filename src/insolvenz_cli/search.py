"""Suchkriterien, Formularabbildung und clientseitige Filter."""

from __future__ import annotations

import datetime as _dt
import re
from dataclasses import dataclass

from .domain import (
    BUNDESLAENDER,
    GEGENSTAENDE,
    best_match,
    fuzzy_score,
    german_date,
    iso_date,
    normalize,
    normalize_aktenzeichen,
    parse_aktenzeichen,
    parse_iso_date,
    parse_portal_date,
    register_tokens,
    resolve_gegenstand,
    resolve_land,
    strip_wildcards,
    today,
    with_wildcard,
)
from .errors import UsageError
from .htmlparse import SearchForm


@dataclass
class Criteria:
    name: str | None
    sitz: str | None
    land_code: str | None
    land_name: str | None
    gericht: str | None
    gegenstand_key: str | None
    gegenstand_name: str | None
    aktenzeichen: str | None
    register: str | None
    von: _dt.date
    bis: _dt.date
    limit: int

    @property
    def specific(self) -> bool:
        return bool(self.name or self.aktenzeichen or self.register)


def prepare_criteria(args, config: dict, *, for_zeige: bool = False) -> Criteria:
    today_date = today()

    name = (getattr(args, "name", None) or "").strip() or None
    sitz = (getattr(args, "sitz", None) or "").strip() or None
    gericht = (getattr(args, "gericht", None) or "").strip() or None
    aktenzeichen = (getattr(args, "aktenzeichen", None) or "").strip() or None
    register = (getattr(args, "register", None) or "").strip() or None

    land_value = getattr(args, "land", None)
    land_code = None
    land_label = None
    if land_value:
        resolved = resolve_land(land_value)
        if resolved is None:
            codes = ", ".join(BUNDESLAENDER)
            raise UsageError(
                f"Unbekanntes Bundesland: {land_value!r}",
                f"Kürzel oder Name verwenden, z. B. bw oder Bayern ({codes})",
            )
        land_code, land_label = resolved
    else:
        configured = resolve_land(config.get("land"))
        if configured:
            land_code, land_label = configured

    gegenstand_key = None
    gegenstand_name = None
    gegenstand_value = getattr(args, "gegenstand", None)
    if gegenstand_value:
        resolved = resolve_gegenstand(gegenstand_value)
        if resolved is None:
            keys = ", ".join(GEGENSTAENDE)
            raise UsageError(
                f"Unbekannter Gegenstand: {gegenstand_value!r}",
                f"Gegenstand per Name angeben, z. B. eroeffnung ({keys})",
            )
        gegenstand_key, gegenstand_name, _ = resolved

    if aktenzeichen and parse_aktenzeichen(aktenzeichen) is None:
        raise UsageError(
            f"Aktenzeichen nicht erkannt: {aktenzeichen!r}",
            'Format wie "3 IN 718/25" verwenden',
        )

    von, bis = _date_range(args, today_date)

    if not (
        for_zeige
        or name
        or sitz
        or gericht
        or aktenzeichen
        or register
        or gegenstand_key
        or land_code
    ):
        raise UsageError(
            "Keine Suchkriterien angegeben",
            'z. B. `insolvenz suche "Muster GmbH" --land bw --tage 7`',
        )

    if not (name or aktenzeichen or register):
        if land_code is None:
            raise UsageError(
                "Ohne Name, Aktenzeichen oder Register ist ein Bundesland Pflicht",
                "z. B. `insolvenz config land bw` oder `--land bw` angeben",
            )
        days = (bis - von).days + 1
        if days > 14:
            raise UsageError(
                "Ohne Name, Aktenzeichen oder Register sind höchstens 14 Tage erlaubt",
                "Zeitraum mit `--tage 14` oder `--von/--bis` auf 14 Tage begrenzen",
            )

    try:
        limit = int(getattr(args, "limit", 20) or 20)
    except (TypeError, ValueError):
        raise UsageError(
            "--limit erwartet eine ganze Zahl", "z. B. `--limit 5`"
        )
    if limit < 1:
        raise UsageError("--limit muss mindestens 1 sein", "z. B. `--limit 5`")

    return Criteria(
        name=name,
        sitz=sitz,
        land_code=land_code,
        land_name=land_label,
        gericht=gericht,
        gegenstand_key=gegenstand_key,
        gegenstand_name=gegenstand_name,
        aktenzeichen=aktenzeichen,
        register=register,
        von=von,
        bis=bis,
        limit=limit,
    )


def _date_range(args, today_date: _dt.date) -> tuple[_dt.date, _dt.date]:
    tage = getattr(args, "tage", None)
    von_raw = getattr(args, "von", None)
    bis_raw = getattr(args, "bis", None)

    if tage is not None and (von_raw or bis_raw):
        raise UsageError(
            "--tage ist nicht mit --von oder --bis kombinierbar",
            "entweder `--tage N` oder `--von/--bis` angeben",
        )
    if tage is not None:
        try:
            tage_int = int(tage)
        except (TypeError, ValueError):
            raise UsageError("--tage erwartet eine ganze Zahl", "z. B. `--tage 7`")
        if tage_int < 1 or tage_int > 3660:
            raise UsageError(
                "--tage muss zwischen 1 und 3660 liegen", "z. B. `--tage 7`"
            )
        return today_date - _dt.timedelta(days=tage_int - 1), today_date

    if von_raw and bis_raw:
        von = parse_iso_date(von_raw, "--von")
        bis = parse_iso_date(bis_raw, "--bis")
    elif bis_raw:
        bis = parse_iso_date(bis_raw, "--bis")
        von = bis - _dt.timedelta(days=13)
    elif von_raw:
        von = parse_iso_date(von_raw, "--von")
        bis = today_date
    else:
        von = today_date - _dt.timedelta(days=13)
        bis = today_date

    if von > bis:
        raise UsageError(
            "Der Beginn liegt nach dem Ende des Zeitraums",
            "`--von` und `--bis` in richtiger Reihenfolge angeben",
        )
    return von, bis


def criteria_json(crit: Criteria) -> dict:
    data = {
        "land": crit.land_code,
        "von": iso_date(crit.von),
        "bis": iso_date(crit.bis),
        "limit": crit.limit,
    }
    for key in ("name", "sitz", "gericht", "gegenstand_key", "aktenzeichen", "register"):
        value = getattr(crit, key)
        if value:
            data[key] = value
    return data


def _select_by_value(form: SearchForm, needle: str, value: str) -> bool:
    name = form.select_name(needle)
    if name is None:
        return False
    for option_value, _label in form.selects.get(name, []):
        if option_value == value:
            form.fields[name] = option_value
            return True
    return False


def _select_first(form: SearchForm, needle: str) -> None:
    name = form.select_name(needle)
    if name is None:
        return
    options = form.selects.get(name, [])
    if options:
        form.fields[name] = options[0][0]


def apply_criteria(
    form: SearchForm, crit: Criteria, court_loader=None
) -> None:
    if crit.land_code:
        name = form.select_name("bundesland")
        chosen = None
        if name is not None:
            for value, label in form.selects.get(name, []):
                if value == crit.land_code or normalize(label) == normalize(
                    crit.land_name or ""
                ):
                    chosen = value
                    break
        if name is None or chosen is None:
            raise UsageError(
                "Bundesland kommt im Portalformular nicht vor",
                "Bundesland per Kürzel angeben, z. B. `--land bw`",
            )
        form.fields[name] = chosen
    else:
        _select_first(form, "bundesland")

    _select_first(form, "wildcard")
    wildcard_name = form.select_name("wildcard")
    if wildcard_name is not None:
        for value, label in form.selects.get(wildcard_name, []):
            if label.strip() == "*":
                form.fields[wildcard_name] = value
                break

    if crit.gericht:
        name = form.select_name("insolvenzgericht")
        options = form.selects.get(name, []) if name else []
        if not options and court_loader is not None:
            options = court_loader(crit.land_code)
            name = form.select_name("insolvenzgericht")
        match = best_match(crit.gericht, options)
        if match is None or name is None:
            raise UsageError(
                f"Insolvenzgericht nicht gefunden: {crit.gericht!r}",
                "mit `insolvenz gerichte --land <land>` die Namen anzeigen",
            )
        form.fields[name] = match[0]

    if crit.gegenstand_key:
        name = form.select_name("gegenstand")
        if name is not None:
            options = form.selects.get(name, [])
            if crit.gegenstand_key == "alle":
                form.fields[name] = options[0][0] if options else "NO_CODE"
            else:
                _name, words = GEGENSTAENDE[crit.gegenstand_key]
                chosen = None
                for value, label in options:
                    label_n = normalize(label)
                    if any(normalize(word) in label_n for word in words):
                        chosen = value
                        break
                    if normalize(value) == crit.gegenstand_key:
                        chosen = value
                        break
                if chosen is None:
                    available = ", ".join(label for _value, label in options)
                    raise UsageError(
                        f"Gegenstand nicht im Portalformular vorhanden: {crit.gegenstand_key}",
                        f"Verfügbar: {available}",
                    )
                form.fields[name] = chosen

    if form.input_name("datumVon"):
        form.set("datumVon", iso_date(crit.von))
    if form.input_name("datumBis"):
        form.set("datumBis", iso_date(crit.bis))

    if crit.name:
        form.set("firmaNachName", with_wildcard(crit.name))
    if crit.sitz:
        form.set("sitzWohnsitz", with_wildcard(crit.sitz))

    if crit.aktenzeichen:
        parsed = parse_aktenzeichen(crit.aktenzeichen)
        if parsed:
            abteilung, registerzeichen, laufende, jahr = parsed
            _select_by_value(form, "som_registerzeichen", registerzeichen)
            zeichen_name = form.select_name("som_registerzeichen")
            if zeichen_name is not None:
                options = form.selects.get(zeichen_name, [])
                match = best_match(registerzeichen, options, threshold=0.99)
                if match is not None:
                    form.fields[zeichen_name] = match[0]
            form.set("itx_abteilung", abteilung)
            form.set("itx_lfdNr", laufende)
            form.set("itx_jahr", jahr)

    if crit.register:
        match = re.match(
            r"^\s*(.*?)\s+(HRA|HRB|PR|VR|GnR|GsR)\s+(\S+)\s*$",
            crit.register,
            re.I,
        )
        if match is None:
            raise UsageError(
                f"Registereintrag nicht erkannt: {crit.register!r}",
                'Format "Registergericht HRB Nummer" verwenden, z. B. "Stuttgart HRB 799053"',
            )
        gericht, art, nummer = match.group(1), match.group(2), match.group(3)
        gericht_name = form.select_name("som_registergericht")
        if gericht_name is not None:
            best = best_match(gericht, form.selects.get(gericht_name, []))
            if best is not None:
                form.fields[gericht_name] = best[0]
        art_name = form.select_name("som_registerart")
        if art_name is not None:
            for value, label in form.selects.get(art_name, []):
                if normalize(value) == normalize(art) or normalize(label) == normalize(art):
                    form.fields[art_name] = value
                    break
        form.set("itx_registernummer", nummer)


def normalize_row(row: dict) -> dict:
    raw_date = (row.get("datum") or "").strip()
    parsed = parse_portal_date(raw_date)
    detail = row.get("detail") or {}
    return {
        "datum": iso_date(parsed) if parsed else raw_date,
        "datum_anzeige": german_date(parsed) if parsed else raw_date,
        "aktenzeichen": " ".join((row.get("aktenzeichen") or "").split()),
        "gericht": " ".join((row.get("gericht") or "").split()),
        "schuldner": " ".join((row.get("schuldner") or "").split()),
        "sitz": " ".join((row.get("sitz") or "").split()),
        "register": " ".join((row.get("register") or "").split()),
        "detail": {
            "action": detail.get("action") or "/ap/ergebnis.jsf",
            "source": detail.get("image"),
            "fields": dict(detail.get("fields") or {}),
        },
    }


def dedupe_key(item: dict) -> tuple:
    return tuple(
        normalize(item.get(key) or "")
        for key in ("datum", "aktenzeichen", "gericht", "schuldner", "sitz", "register")
    )


def make_matcher(crit: Criteria):
    name_needle = normalize(strip_wildcards(crit.name)) if crit.name else None
    sitz_needle = normalize(strip_wildcards(crit.sitz)) if crit.sitz else None
    gericht_needle = normalize(crit.gericht) if crit.gericht else None
    az_needle = normalize_aktenzeichen(crit.aktenzeichen) if crit.aktenzeichen else None
    register_needles = register_tokens(crit.register) if crit.register else []

    def match(item: dict) -> bool:
        if name_needle and name_needle not in normalize(item.get("schuldner")):
            return False
        if sitz_needle and sitz_needle not in normalize(item.get("sitz")):
            return False
        if gericht_needle:
            row_gericht = normalize(item.get("gericht"))
            if gericht_needle not in row_gericht and fuzzy_score(
                gericht_needle, row_gericht
            ) < 0.72:
                return False
        if az_needle and az_needle != normalize_aktenzeichen(item.get("aktenzeichen")):
            return False
        if register_needles:
            row_register = normalize(item.get("register"))
            if any(token not in row_register for token in register_needles):
                return False
        parsed = parse_portal_date(item.get("datum"))
        if parsed is None:
            return False
        if parsed < crit.von or parsed > crit.bis:
            return False
        return True

    return match
