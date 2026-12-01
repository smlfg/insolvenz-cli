"""Kommandozeile für ``insolvenz``."""

from __future__ import annotations

import argparse
import json
import sys

from . import __version__
from . import commands
from .errors import ToolError, UsageError


class _Parser(argparse.ArgumentParser):
    def error(self, message):  # noqa: D401 - argparse-Schnittstelle
        raise UsageError(message, "mit `insolvenz --help` die Befehle anzeigen")


def _add_json(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "--json",
        action="store_true",
        default=argparse.SUPPRESS,
        help="Ausgabe als JSON (auch nach dem Unterkommando erlaubt)",
    )


def build_parser() -> argparse.ArgumentParser:
    parser = _Parser(
        prog="insolvenz",
        description=(
            "Insolvenzbekanntmachungen im Terminal durchsuchen, Texte lesen "
            "und eine Watchlist prüfen."
        ),
    )
    parser.add_argument(
        "--version", action="version", version=f"insolvenz {__version__}"
    )
    parser.add_argument(
        "--json",
        action="store_true",
        default=False,
        help="Ausgabe als JSON (auch nach dem Unterkommando erlaubt)",
    )
    subparsers = parser.add_subparsers(dest="kommando", metavar="BEFEHL")

    suche = subparsers.add_parser(
        "suche", help="Bekanntmachungen suchen", description="Bekanntmachungen suchen"
    )
    suche.add_argument("name", nargs="?", help="Firma oder Nachname")
    suche.add_argument("--sitz", help="Sitz oder Wohnsitz")
    suche.add_argument("--land", help="Bundesland per Kürzel oder Name")
    suche.add_argument("--gericht", help="Insolvenzgericht per Name")
    suche.add_argument("--gegenstand", help="z. B. eroeffnung, abweisung, termine")
    suche.add_argument("--aktenzeichen", help='z. B. "3 IN 718/25"')
    suche.add_argument(
        "--register", help='z. B. "Stuttgart HRB 799053"'
    )
    suche.add_argument("--von", help="Zeitraum ab JJJJ-MM-TT")
    suche.add_argument("--bis", help="Zeitraum bis JJJJ-MM-TT")
    suche.add_argument("--tage", help="letzte N Tage (Standard 14)")
    suche.add_argument("--limit", help="höchstens N Treffer (Standard 20)")
    _add_json(suche)
    suche.set_defaults(handler=commands.cmd_suche)

    zeige = subparsers.add_parser(
        "zeige",
        help="Veröffentlichungstext anzeigen",
        description="Veröffentlichungstext einer Bekanntmachung anzeigen",
    )
    zeige.add_argument(
        "referenz", help="Nummer aus der letzten Suche oder Aktenzeichen"
    )
    zeige.add_argument(
        "--erster",
        action="store_true",
        help="bei mehreren Treffern ohne Rückfrage den ersten nehmen",
    )
    _add_json(zeige)
    zeige.set_defaults(handler=commands.cmd_zeige)

    gerichte = subparsers.add_parser(
        "gerichte",
        help="Insolvenzgerichte eines Bundeslands",
        description="Insolvenzgerichte eines Bundeslands alphabetisch auflisten",
    )
    gerichte.add_argument("--land", help="Bundesland per Kürzel oder Name")
    _add_json(gerichte)
    gerichte.set_defaults(handler=commands.cmd_gerichte)

    watch = subparsers.add_parser(
        "watch",
        help="Watchlist pflegen und prüfen",
        description="Watchlist pflegen und auf neue Bekanntmachungen prüfen",
    )
    _add_json(watch)
    watch.set_defaults(handler=commands.cmd_watch, watch_action=None)
    watch_sub = watch.add_subparsers(dest="watch_action", metavar="AKTION")

    watch_add = watch_sub.add_parser(
        "add", help="Eintrag anlegen", description="Watchlist-Eintrag anlegen"
    )
    watch_add.add_argument("name", help="Firma oder Name")
    watch_add.add_argument("--sitz", help="Sitz oder Wohnsitz")
    watch_add.add_argument("--land", help="Bundesland per Kürzel oder Name")
    _add_json(watch_add)
    watch_add.set_defaults(handler=commands.cmd_watch, watch_action="add")

    watch_list = watch_sub.add_parser(
        "list", help="Einträge anzeigen", description="Watchlist anzeigen"
    )
    _add_json(watch_list)
    watch_list.set_defaults(handler=commands.cmd_watch, watch_action="list")

    watch_remove = watch_sub.add_parser(
        "remove", help="Eintrag löschen", description="Watchlist-Eintrag löschen"
    )
    watch_remove.add_argument("name", help="Firma oder Name")
    _add_json(watch_remove)
    watch_remove.set_defaults(handler=commands.cmd_watch, watch_action="remove")

    config = subparsers.add_parser(
        "config",
        help="Konfiguration anzeigen oder setzen",
        description="Konfiguration anzeigen oder das Standard-Bundesland setzen",
    )
    config.add_argument("bereich", nargs="?", help="z. B. land")
    config.add_argument("wert", nargs="?", help="z. B. bw")
    _add_json(config)
    config.set_defaults(handler=commands.cmd_config)

    return parser


def _guess_command(argv: list[str]) -> str:
    for token in argv:
        if not token.startswith("-"):
            return token
    return "insolvenz"


def _report(exc: ToolError, json_mode: bool, kommando: str) -> int:
    if json_mode:
        data = {
            "kommando": kommando,
            "fehler": exc.message,
            "exit": exc.exit_code,
        }
        if exc.hinweis:
            data["hinweis"] = exc.hinweis
        print(json.dumps(data, ensure_ascii=False))
    else:
        print(f"Fehler: {exc.message}", file=sys.stderr)
        if exc.hinweis:
            print(f"Nächster Schritt: {exc.hinweis}", file=sys.stderr)
    return exc.exit_code


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    json_mode = "--json" in argv or not sys.stdout.isatty()
    kommando = _guess_command(argv)

    parser = build_parser()
    try:
        args = parser.parse_args(argv)
    except SystemExit as exc:
        code = exc.code
        return code if isinstance(code, int) else 0
    except UsageError as exc:
        return _report(exc, json_mode, kommando)

    handler = getattr(args, "handler", None)
    if handler is None:
        parser.print_help()
        return 0

    try:
        return handler(args)
    except ToolError as exc:
        return _report(exc, json_mode, kommando)
    except (KeyboardInterrupt, EOFError):
        if json_mode:
            print(
                json.dumps(
                    {"kommando": kommando, "fehler": "abgebrochen", "exit": 130},
                    ensure_ascii=False,
                )
            )
        else:
            print("\nAbgebrochen.", file=sys.stderr)
        return 130
    except BrokenPipeError:
        return 0
    except Exception as exc:  # noqa: BLE001 - nie Tracebacks im Terminal
        message = f"Unerwarteter Fehler: {type(exc).__name__}: {exc}"
        if json_mode:
            print(
                json.dumps(
                    {
                        "kommando": kommando,
                        "fehler": message,
                        "exit": 3,
                        "hinweis": "mit `insolvenz --help` die Befehle anzeigen",
                    },
                    ensure_ascii=False,
                )
            )
        else:
            print(f"Fehler: {message}", file=sys.stderr)
            print(
                "Nächster Schritt: mit `insolvenz --help` die Befehle anzeigen",
                file=sys.stderr,
            )
        return 3
