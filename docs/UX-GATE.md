# UX-Gate-Bericht

- Datum: 2026-12-01
- Repo: `smlfg/insolvenz-cli`
- Tool: `insolvenz`
- Frisches venv, Installation über `pyproject.toml`, Test gegen Fake-Server
  über `INSOLVENZ_BASE_URL`.

## Ergebnis

| Gate | Befehl | Exit |
|---|---|---|
| UX-Check | `python3 tests/harness/ux_check.py . --report scratch/ux_check.md` | 0 (PASS) |
| UX-Session | `python3 tests/harness/ux_session.py . --report scratch/ux_session.md` | 0 (PASS) |

## UX-Check (UX00–UX09)

| ID | Ergebnis | Befund |
|---|---|---|
| UX00 | PASS | 12 Request(s) am Fake-Server, keine Fremdverbindung |
| UX01 | PASS | docs/UX.md: 4 Sitzungen, 0 formsteps |
| UX02 | PASS | keine Credential-Env-Variablen gefunden |
| UX03 | PASS | --help, --version und 5 Unterkommandos mit Exit 0 |
| UX04 | PASS | 5 Unterkommandos ohne Pflicht-Option statt positional |
| UX05 | PASS | 4 Sitzungen ohne JSON/Traceback im TTY |
| UX06 | PASS | Schnellstart: 7 Tool-Befehle, Installation passt |
| UX07 | PASS | keine ux-formsteps, keine schreibende Aktion |
| UX08 | PASS | keine ux-formsteps, keine schreibende Aktion |
| UX09 | SKIP | keine schreibende Sitzung |

## UX-Session (4 Sitzungen)

| Sitzung | Lauf | Ergebnis | Befund |
|---|---|---|---|
| Installation und Suche nach Sitz | 1 | PASS | OK |
| Suche nach Firma und Gegenstand | 1 | PASS | OK |
| Veröffentlichungstext anzeigen | 1 | PASS | OK |
| Watchlist anlegen und prüfen | 1 | PASS | OK |
