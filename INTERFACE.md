# Schnittstelle – insolvenz

Befehl im PATH: `insolvenz` (Console-Script, Python >= 3.10).
Globale Option `--json` ist vor **oder** nach dem Unterkommando erlaubt.
`--version` und `--help` enden immer mit Exit 0.

## Unterkommandos

### `insolvenz suche [NAME] [Optionen]`

Sucht Bekanntmachungen. `NAME` ist optional und meint Firma oder Nachnamen.
Ohne eigene Wildcard ergänzt das Tool beidseitig `*`; Wildcards `* + % #`
werden wie im Portal behandelt.

| Option | Bedeutung |
|---|---|
| `--sitz ORT` | Sitz oder Wohnsitz (mindestens zwei Zeichen) |
| `--land LAND` | Bundesland per Kürzel oder Name, z. B. `bw`, `Baden-Württemberg`; Standard aus Config |
| `--gericht NAME` | Insolvenzgericht per Name, tippfehlertolerant |
| `--gegenstand WERT` | `eroeffnung`, `abweisung`, `termine`, `verteilungsverzeichnis`, `entscheidungen`, `restschuldbefreiung`, `sonstiges`, `alle` (auch deutsche Anzeigeformen) |
| `--aktenzeichen AZ` | z. B. `"3 IN 718/25"` |
| `--register EINTRAG` | z. B. `"Stuttgart HRB 799053"` (Registergericht + Registerart + Nummer) |
| `--von JJJJ-MM-TT` | Beginn des Veröffentlichungszeitraums |
| `--bis JJJJ-MM-TT` | Ende des Zeitraums; nicht mit `--tage` kombinierbar |
| `--tage N` | letzte N Tage bis einschließlich „heute“; Standard 14 |
| `--limit N` | höchstens N Treffer nach Deduplizierung und Filterung; Standard 20 |

„Heute“ ist das lokale Datum, im Test `INSOLVENZ_HEUTE=JJJJ-MM-TT`.
Filter (Name, Sitz, Land, Gericht, Gegenstand, Datum) werden clientseitig gegen
jeden Treffer erzwungen. Erst danach greifen Deduplizierung, Sortierung und
`--limit`. Liefert die Quelle eine Folgeseite, wird sie nachgeladen, bis `N`
passende Treffer erreicht sind oder die Quelle endet.

Schutzgrenze: Ohne Name, Aktenzeichen oder Register sind höchstens ein
Bundesland und 14 Tage erlaubt. Fehlt dann `--land` und ist keine
Standardkonfiguration gesetzt, endet der Befehl mit Exit 2 und nennt
`insolvenz config land <land>` als nächsten Schritt.

### `insolvenz zeige REFERENZ [--erster]`

Zeigt den Veröffentlichungstext.

- `REFERENZ` ist entweder die Nummer aus der letzten Suche (z. B. `1`) oder ein
  Aktenzeichen (z. B. `"3 IN 718/25"`).
- Bei mehreren passenden Treffern fragt das Tool im TTY nummeriert nach. Ohne
  TTY gibt es die nummerierte Liste und Exit 2; `--erster` wählt ohne Rückfrage
  den ersten Treffer (für Agenten).
- Unbekannte oder abgelaufene Bekanntmachung: Exit 1, Ausgabe enthält
  `nicht gefunden` und den nächsten Schritt (`insolvenz suche ...`).

### `insolvenz gerichte [--land LAND]`

Listet die Insolvenzgerichte eines Bundeslands (per Name, ohne interne Codes).
Ohne `--land` gilt die Standardkonfiguration. Ausgabe alphabetisch.

### `insolvenz watch add NAME [--sitz ORT] [--land LAND]`

Legt einen Watchlist-Eintrag an. Doppelte Einträge werden nicht erzeugt.
`--land` ist optional und dient als Suchstandard für diesen Eintrag.

### `insolvenz watch list`

Listet die Watchlist nummeriert.

### `insolvenz watch remove NAME`

Löscht einen Eintrag; unbekannte Namen sind kein Fehler (idempotent).

### `insolvenz watch`

Prüft alle Einträge auf Bekanntmachungen der letzten 14 Tage und meldet nur
neue Einträge. Gespeichert werden nur Aktenzeichen, Datum und Hash, nie der
Veröffentlichungstext. Exit 0 auch ohne neue Treffer.

### `insolvenz config [land [LAND]]`

- `insolvenz config` zeigt die aktuelle Konfiguration.
- `insolvenz config land LAND` setzt das Standard-Bundesland dauerhaft.
- `insolvenz config land` zeigt nur das Standard-Bundesland.
- Unbekanntes Land: Exit 2 mit Liste der gültigen Kürzel.

## Ausgabeformate

- Im TTY: lesbarer Text mit deutschen Überschriften und nummerierten Treffern.
- Ohne TTY oder mit `--json`: genau ein JSON-Objekt auf stdout, keine Prompts
  auf stdout. Hinweise und Fehler stehen bei `--json` im JSON-Objekt; ohne
  `--json` auf stderr.
- Ein Suchtreffer enthält mindestens: `nummer`, `datum` (`JJJJ-MM-TT`),
  `aktenzeichen`, `gericht`, `schuldner`, `sitz`, `register`.
- Bei `--json` gilt einheitlich:

```json
{"kommando": "suche", "kriterien": {}, "anzahl": 0, "treffer": []}
```

Fehler mit `--json`:

```json
{"kommando": "zeige", "fehler": "nicht gefunden", "exit": 1, "hinweis": "insolvenz suche \"3 IN 999/99\""}
```

## Exit-Codes

| Code | Bedeutung |
|---|---|
| `0` | Erfolg, auch bei leerer Trefferliste oder keinen neuen Watch-Treffern |
| `1` | Angefragte Bekanntmachung nicht gefunden (404, 410, Redirect auf Suche, falscher Inhaltstyp) |
| `2` | Aufruf-, Validierungs- oder Konfigurationsfehler (inkl. Überschreitung der Datenschutzgrenze); Portal meldet zu viele Treffer (>1000) |
| `3` | Netz- oder Quellenfehler (Timeout, HTTP 5xx, unerwartetes HTML/XML) |
| `4` | Zugriff verweigert bzw. Portal verlangt Login oder lehnt Kriterien ab (derzeit nicht genutzt) |

Es gibt keine Tracebacks, auch nicht bei Strg+C oder EOF. Jede Fehlermeldung
nennt den nächsten sinnvollen Schritt.

## Umgebungsvariablen

| Variable | Bedeutung |
|---|---|
| `INSOLVENZ_BASE_URL` | Basis-URL, Standard `https://neu.insolvenzbekanntmachungen.de`; für Fake-Server |
| `INSOLVENZ_HEUTE` | Testdatum `JJJJ-MM-TT` für `--tage` und Watchlist |
| `XDG_CONFIG_HOME` | Basis für die Konfiguration, Standard `~/.config` |
| `XDG_STATE_HOME` | Basis für Watchlist und letzte Suche, Standard `~/.local/state` |
| `XDG_CACHE_HOME` | Basis für den Ergebnislisten-Cache, Standard `~/.cache` |

Es gibt keine Zugangsdaten-Env: Das Portal ist öffentlich und read-only.

## Config-, State- und Cache-Pfade

| Inhalt | Pfad | Rechte |
|---|---|---|
| Konfiguration (Standard-Bundesland) | `${XDG_CONFIG_HOME:-~/.config}/insolvenz-cli/config.json` | Datei 0600, Ordner 0700 |
| Watchlist und letzte Suche (nur Hash/Aktenzeichen/Datum) | `${XDG_STATE_HOME:-~/.local/state}/insolvenz-cli/state.json` | Datei 0600, Ordner 0700 |
| Ergebnislisten-Cache (10 Minuten) | `${XDG_CACHE_HOME:-~/.cache}/insolvenz-cli/` | Ordner 0700 |

Watchlist und letzte Suche werden nie in das Arbeitsverzeichnis oder ins Repo
geschrieben. Veröffentlichungstexte werden nicht dauerhaft gespeichert.

## Gemeinsame Regeln

- Bundesland, Gericht und Gegenstand werden per Name angegeben, nie als interne
  Portal-Codes.
- `--json` in Unterparsern nutzt `default=argparse.SUPPRESS`, damit der globale
  Wert nicht überschrieben wird.
- Env- und Config-Werte werden validiert; ungültige URLs, Zahlen oder Daten
  ergeben Exit 2 ohne Traceback.
- Maximal ein Request pro Sekunde, User-Agent mit Repo-URL
  `https://github.com/smlfg/insolvenz-cli`.
