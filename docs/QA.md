# Pflicht-QA – insolvenz-cli

- Datum: 2026-12-01
- Geprüfter Stand: Commit `8d3982a`, Version `0.1.0`
- Installation: `pipx install git+https://github.com/smlfg/insolvenz-cli` in
  `scratch/pipx`; laut `direct_url.json` wurde Commit `8d3982a` installiert,
  also derselbe Stand wie `HEAD`.
- Prüfer: eigener QA-Lauf (nicht der Entwickler). Es wurden nur Dateien in
  diesem Repo gelesen und nur lesende Requests an das Portal gesendet.
- Umgebung: Linux, Python 3.14.7 im pipx-Venv, Pseudo-Terminal über
  `script -qec`, Fake-Server aus `tests/harness/fake_server.py` mit den
  `ux-routes` aus `docs/UX.md`.
- Datenschutz: Live-Ausgaben nur aggregiert ausgewertet. Bekanntmachungstexte
  und Personennamen wurden nicht in dieses Dokument übernommen; temporäre
  Live-Ausgaben lagen nur unter `scratch/` und wurden nach der Auswertung
  gelöscht.

## Ergebnis

**29 OK, 4 FAIL, 1 SKIP (34 Zeilen).**

| # | Prüfung | Befehl | Erwartet | Ergebnis | Beleg (gekürzt) |
|---|---|---|---|---|---|
| 1 | Frische pipx-Installation | `cat scratch/qa/pipx-install.log`; `insolvenz --version` | installiert, Version 0.1.0 | OK | Exit 0; `direct_url` = `8d3982a`; `insolvenz 0.1.0` |
| 2 | `--help` | `script -qec "insolvenz --help"` | Exit 0, lesbar | OK | Exit 0, Unterkommandos sichtbar |
| 3 | `--version` | `script -qec "insolvenz --version"` | Exit 0 | OK | Exit 0 |
| 4 | README-Schnellstart gegen Fake-Server | 7 Quickstart-Zeilen, `INSOLVENZ_BASE_URL` | alle Exit 0, Textausgabe | OK | 03–10: alle Exit 0, Treffer/Detail/Watch plausibel |
| 5 | README-Schnellstart live | 7 Quickstart-Zeilen unverändert | komplett durchlaufen | **FAIL** | Zeile 3 (synthetische Firma) 0 Treffer; Zeile 4 `zeige 1` Exit 1 |
| 6 | Live-Suche Sitz | `insolvenz suche --sitz Heilbronn --land bw --tage 7 --json` | plausibel, Filter halten | OK | 19 Treffer, alle Sitz/Datum/Bundesland, 0 Duplikate, Datum absteigend |
| 7 | Live-Suche Firma + Gegenstand | `insolvenz suche "GmbH" --land bw --gegenstand eroeffnung --tage 7 --limit 5 --json` | alle Firma/Gegenstand | OK | 5/5 Name enthält GmbH; 5/5 Detailtexte nennen Eröffnung |
| 8 | Gerichte | `insolvenz gerichte --land bw --json` | alphabetisch, vollständig | OK | 24 Gerichte, alphabetisch ab Aalen |
| 9 | Gericht tippfehlertolerant | `--gericht Heilbrnn` | findet Heilbronn | OK | 5/5 Treffer Gericht Heilbronn |
| 10 | Umlaute | `--land "Baden-Württemberg"`, `--gegenstand "Eröffnung"` | funktioniert | OK | beide Exit 0, Kriterien korrekt aufgelöst |
| 11 | Landfilter über alle Treffer | BW- und BY-Suche gegen `gerichte`-Listen | alle Gerichte im Land | OK | BW: 19/19 (Sitz) und 5/5 (Firma); BY: 10/10 |
| 12 | Sitz- und Datumsfilter | `--sitz …`, `--von/--bis` | alle Treffer passen | OK | Sitz 19/19; Datum 5/5 im Fenster |
| 13 | Aktenzeichenfilter | `--aktenzeichen "1 IN 67/26"` | exakt | OK | 1/1 exakt |
| 14 | Registerfilter | `--register "Freiburg im Breisgau HRB 611637"` | alle Tokens | OK | 1/1 enthält Gericht + HRB-Nummer |
| 15 | Limit | `--limit 2` | genau 2 nach Filterung | OK | 2 Treffer |
| 16 | Deduplizierung/Sortierung | drei Live-Ergebnislisten | keine Duplikate | OK | 0 Duplikate in 19/5/10 Treffern |
| 17 | Leere Trefferliste | synthetischer Firmenname | Exit 0, Anzahl 0 | OK | `anzahl: 0`, Exit 0 |
| 18 | `zeige` per Nummer | `insolvenz zeige 1` … `5` | Text, Exit 0 | OK | 5/5 Exit 0, Text vorhanden |
| 19 | `zeige` per Aktenzeichen | `insolvenz zeige "1 IN 67/26" --erster --json` | Text, Exit 0 | OK | Exit 0, Text vorhanden |
| 20 | `zeige` mehrdeutig ohne TTY | `insolvenz zeige "1 IN 67/26" --json` | Liste + Exit 2 | OK | 13 Kandidaten, Exit 2, Hinweis auf `--erster` |
| 21 | Interaktiver Prompt, EOF/falsche Eingabe | `script` + Ctrl+D bzw. `0` bei mehrdeutigem `zeige` | Prompt, sauberer Abbruch | OK | Prompt erschien; Exit 2; kein Traceback |
| 22 | Watchlist live | `watch add/list`, `watch`, `watch remove` | Exit 0, nur Neue | OK | add/list/check/remove Exit 0; zweiter Check „keine neuen“ |
| 23 | Konfiguration | `config land bw`, `config`, `config land` | Exit 0; Rechte 0700/0600 | OK | Datei 0600, Ordner 0700 |
| 24 | `--json` vor/nach Unterkommando | `suche`, `zeige`, `gerichte`, `watch`, `config` im TTY | je ein valides JSON | OK | 8 Läufe, alle parsebar |
| 25 | Terminalausgabe | `script`-Sitzungen ohne `--json` | Text, kein JSON | OK | lesbare deutsche Überschriften |
| 26 | Netzfehler | `INSOLVENZ_BASE_URL=http://127.0.0.1:1` | Exit 3, nächster Schritt | OK | „Portal nicht erreichbar …“, kein Traceback |
| 27 | Ungültige Basis-URL | `INSOLVENZ_BASE_URL=nicht-eine-url` | Exit 2, Hinweis | OK | „Basis-URL ist ungültig“ |
| 28 | Eingabevalidierung | Land, Datum, Gegenstand, Gericht, Limit, Tage, `--von > --bis`, `--tage`+`--bis` | Exit 2 + nächster Schritt | OK | 8/8 Exit 2 mit Hinweis |
| 29 | Datenschutzgrenzen | `>14` Tage ohne Name/AZ/Register; fehlendes Land | Exit 2 + nächster Schritt | OK | beide Exit 2 mit konkretem Hinweis |
| 30 | Suche nur mit Bundesland | `insolvenz suche --land bw --tage 7 --json` | laut `INTERFACE.md` erlaubt (1 Land, 14 Tage) | **FAIL** | Exit 2 „Keine Suchkriterien angegeben“ |
| 31 | Fehlertext bei ungültigem Limit | `insolvenz suche … --limit abc --json` | nennt `--limit` | **FAIL** | Meldung nennt `–-limit` (U+2013 statt `--`) |
| 32 | `zeige` nach leerer letzter Suche | `insolvenz zeige 1` nach 0-Treffer-Suche | „letzte Suche ohne Treffer“ | **FAIL** | Meldung „keine letzte Suche vorhanden“ |
| 33 | Testsuite | `scratch/venv/bin/pytest -q` | grün | OK | 66 passed |
| 34 | Login/EOF | kein `login`-Befehl vorhanden | SKIP (read-only) | SKIP | UX09 SKIP; interaktiver Prompt in Zeile 21 geprüft |

## Offene FAILs

### FAIL 1 – README-Schnellstart live bricht bei `insolvenz zeige 1` ab

Der Schnellstart enthält eine Suche nach einer synthetischen Firma. Diese
liefert live 0 Treffer und überschreibt die letzte Suche. Der direkt folgende
Befehl `insolvenz zeige 1` endet deshalb mit Exit 1.

```text
$ insolvenz suche "Muster GmbH" --land bw --tage 7
Suche: Firma/Name „Muster GmbH“ ...
Keine Bekanntmachungen.                 # Exit 0
$ insolvenz zeige 1
Fehler: Bekanntmachung nicht gefunden: keine letzte Suche vorhanden
Nächster Schritt: zuerst `insolvenz suche "Firma" --land bw --tage 7` ausführen
                                        # Exit 1
```

Erwartet: Der abtippbare Schnellstart läuft als Ganzes durch oder führt mit
einem produktiven Beispiel zum Text. Nicht im Code gefixt (QA-Auftrag).

### FAIL 2 – `zeige` nach leerer letzter Suche meldet falschen Grund

Nach einer Suche mit 0 Treffern existiert sehr wohl eine letzte Suche, sie ist
nur leer. Die Meldung „keine letzte Suche vorhanden“ ist irreführend.

Erwartet: „letzte Suche enthielt keine Treffer“ plus nächster Schritt
(erneut suchen oder andere Kriterien). Nicht im Code gefixt.

### FAIL 3 – Suche nur mit Bundesland widerspricht `INTERFACE.md`

`INTERFACE.md` und `README.md` erlauben ohne Name, Aktenzeichen oder Register
ausdrücklich **ein Bundesland und höchstens 14 Tage**. Das Werkzeug verlangt
zusätzlich ein Kriterium:

```text
$ insolvenz suche --land bw --tage 7 --json
{"kommando": "suche", "fehler": "Keine Suchkriterien angegeben", "exit": 2, ...}
```

Entweder muss die Dokumentation präzisiert werden („mindestens ein weiteres
Kriterium“) oder das Verhalten an die dokumentierte Grenze angepasst werden.
Nicht im Code gefixt.

### FAIL 4 – Fehlertext nennt `–-limit` statt `--limit`

```text
$ insolvenz suche "GmbH" --land bw --tage 7 --limit abc --json
{"fehler": "–-limit erwartet eine ganze Zahl", ...}
```

Das erste Zeichen ist ein Gedankenstrich (U+2013), kein doppeltes Minus. Die
Meldung ist so nicht kopierbar. Der Hinweis darunter (`--limit 5`) ist korrekt.
Nicht im Code gefixt.

## Weitere Hinweise (keine FAILs)

- Live wurde in keiner Abfrage eine Folgeseite geliefert; das Nachladen ist nur
  über Acceptance-Tests/Fake-Daten belegt.
- Der Cache (10 Minuten) wurde angelegt (Dateien 0600, Ordner 0700), die
  zeitliche Ablauffrist wurde nicht künstlich getestet.
- Die Höflichkeitspause von maximal einem Request pro Sekunde wurde per
  Code-Inspektion geprüft, nicht gemessen.
- `zeige <Aktenzeichen>` ist bewusst bundesweit mehrdeutig; das Verhalten
  (Liste + Exit 2 ohne TTY, `--erster` für Agenten) entspricht der Schnittstelle.
