# Pflicht-QA – insolvenz-cli

- Datum: 2026-12-01
- Geprüfter Stand: Commit `dfde4ad` (Fixes), Version `0.1.0`
- Installation: `pipx install git+https://github.com/smlfg/insolvenz-cli` in
  `scratch/pipx`; laut `direct_url.json` wurde der ursprüngliche Stand
  `8d3982a` installiert. Die Nachprüfung der vier FAILs lief auf `dfde4ad` aus
  dem Arbeitsbaum (`scratch/venv`, editable).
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

**34 OK, 0 FAIL, 1 SKIP (35 Zeilen).** Zeile 35 aus der Abnahme am 2026-12-01 (Befund in Zeile 30 korrigiert).

| # | Prüfung | Befehl | Erwartet | Ergebnis | Beleg (gekürzt) |
|---|---|---|---|---|---|
| 1 | Frische pipx-Installation | `cat scratch/qa/pipx-install.log`; `insolvenz --version` | installiert, Version 0.1.0 | OK | Exit 0; `direct_url` = `8d3982a`; `insolvenz 0.1.0` |
| 2 | `--help` | `script -qec "insolvenz --help"` | Exit 0, lesbar | OK | Exit 0, Unterkommandos sichtbar |
| 3 | `--version` | `script -qec "insolvenz --version"` | Exit 0 | OK | Exit 0 |
| 4 | README-Schnellstart gegen Fake-Server | 7 Quickstart-Zeilen, `INSOLVENZ_BASE_URL` | alle Exit 0, Textausgabe | OK | 03–10: alle Exit 0, Treffer/Detail/Watch plausibel |
| 5 | README-Schnellstart live | 7 Quickstart-Zeilen unverändert | komplett durchlaufen | OK (nach Fix 893a481 + dfde4ad) | 6 Tool-Befehle im Pseudo-TTY, alle Exit 0; `zeige 1` folgt der Ortssuche, Detailtext lesbar |
| 6 | Live-Suche Sitz | `insolvenz suche --sitz Heilbronn --land bw --tage 7 --json` | plausibel, Filter halten | OK | 19 Treffer, alle Sitz/Datum/Bundesland, 0 Duplikate, Datum absteigend |
| 7 | Live-Suche Firma + Gegenstand | `insolvenz suche "GmbH" --land bw --gegenstand eroeffnung --tage 7 --limit 5 --json` | alle Firma/Gegenstand | OK | 5/5 Name enthält GmbH; 5/5 Detailtexte nennen Eröffnung |
| 8 | Gerichte | `insolvenz gerichte --land bw --json` | alphabetisch, vollständig | OK | 24 Gerichte, alphabetisch ab Aalen |
| 9 | Gericht tippfehlertolerant | `--gericht Heilbrnn` | findet Heilbronn | OK | 5/5 Treffer Gericht Heilbronn |
| 10 | Umlaute | `--land "Baden-Württemberg"`, `--gegenstand "Eröffnung"` | funktioniert | OK | beide Exit 0, Kriterien korrekt aufgelöst |
| 11 | Landfilter über alle Treffer | BW- und BY-Suche gegen `gerichte`-Listen | alle Gerichte im Land | OK | BW: 19/19 (Sitz) und 5/5 (Firma); BY: 10/10 |
| 12 | Sitz- und Datumsfilter | `--sitz …`, `--von/--bis` | alle Treffer passen | OK | Sitz 19/19; Datum 5/5 im Fenster |
| 13 | Aktenzeichenfilter | `--aktenzeichen "<AZ aus Live-Suche>"` | exakt | OK | 1/1 exakt |
| 14 | Registerfilter | `--register "<Registergericht> HRB <Nr. aus Live-Suche>"` | alle Tokens | OK | 1/1 enthält Gericht + HRB-Nummer |
| 15 | Limit | `--limit 2` | genau 2 nach Filterung | OK | 2 Treffer |
| 16 | Deduplizierung/Sortierung | drei Live-Ergebnislisten | keine Duplikate | OK | 0 Duplikate in 19/5/10 Treffern |
| 17 | Leere Trefferliste | synthetischer Firmenname | Exit 0, Anzahl 0 | OK | `anzahl: 0`, Exit 0 |
| 18 | `zeige` per Nummer | `insolvenz zeige 1` … `5` | Text, Exit 0 | OK | 5/5 Exit 0, Text vorhanden |
| 19 | `zeige` per Aktenzeichen | `insolvenz zeige "<AZ aus Live-Suche>" --erster --json` | Text, Exit 0 | OK | Exit 0, Text vorhanden |
| 20 | `zeige` mehrdeutig ohne TTY | `insolvenz zeige "<AZ aus Live-Suche>" --json` | Liste + Exit 2 | OK | 13 Kandidaten, Exit 2, Hinweis auf `--erster` |
| 21 | Interaktiver Prompt, EOF/falsche Eingabe | `script` + Ctrl+D bzw. `0` bei mehrdeutigem `zeige` | Prompt, sauberer Abbruch | OK | Prompt erschien; Exit 2; kein Traceback |
| 22 | Watchlist live | `watch add/list`, `watch`, `watch remove` | Exit 0, nur Neue | OK | add/list/check/remove Exit 0; zweiter Check „keine neuen“ |
| 23 | Konfiguration | `config land bw`, `config`, `config land` | Exit 0; Rechte 0700/0600 | OK | Datei 0600, Ordner 0700 |
| 24 | `--json` vor/nach Unterkommando | `suche`, `zeige`, `gerichte`, `watch`, `config` im TTY | je ein valides JSON | OK | 8 Läufe, alle parsebar |
| 25 | Terminalausgabe | `script`-Sitzungen ohne `--json` | Text, kein JSON | OK | lesbare deutsche Überschriften |
| 26 | Netzfehler | `INSOLVENZ_BASE_URL=http://127.0.0.1:1` | Exit 3, nächster Schritt | OK | „Portal nicht erreichbar …“, kein Traceback |
| 27 | Ungültige Basis-URL | `INSOLVENZ_BASE_URL=nicht-eine-url` | Exit 2, Hinweis | OK | „Basis-URL ist ungültig“ |
| 28 | Eingabevalidierung | Land, Datum, Gegenstand, Gericht, Limit, Tage, `--von > --bis`, `--tage`+`--bis` | Exit 2 + nächster Schritt | OK | 8/8 Exit 2 mit Hinweis |
| 29 | Datenschutzgrenzen | `>14` Tage ohne Name/AZ/Register; fehlendes Land | Exit 2 + nächster Schritt | OK | beide Exit 2 mit konkretem Hinweis |
| 30 | Suche nur mit Bundesland | `insolvenz suche --land bw --tage 7 --json` | laut `INTERFACE.md` erlaubt (1 Land, 14 Tage) | OK (nach Fix f23b483 + 18c0c97) | Exit 0 bei kleinem Land (HB: 20 Treffer); BW meldet das Portal „zu viele Treffer“ – bis 18c0c97 gab das Tool dafür fälschlich Exit 0 mit 0 Treffern aus, siehe Zeile 35 |
| 31 | Fehlertext bei ungültigem Limit | `insolvenz suche … --limit abc --json` | nennt `--limit` | OK (nach Fix d568664) | Exit 2, Meldung `--limit erwartet eine ganze Zahl`, Hinweis `--limit 5` |
| 32 | `zeige` nach leerer letzter Suche | `insolvenz zeige 1` nach 0-Treffer-Suche | „letzte Suche ohne Treffer“ | OK (nach Fix f0299e5) | Exit 1, Meldung „letzte Suche enthielt keine Treffer“ + nächster Schritt |
| 33 | Testsuite | `scratch/venv/bin/pytest -q` | grün | OK | 72 passed |
| 34 | Login/EOF | kein `login`-Befehl vorhanden | SKIP (read-only) | SKIP | UX09 SKIP; interaktiver Prompt in Zeile 21 geprüft |
| 35 | Quellhinweis „zu viele Treffer“ | `insolvenz suche --land bw --tage 7` (live) | Fehler mit nächstem Schritt, nie `anzahl: 0` | OK (nach Fix 18c0c97) | Exit 2, „Portal meldet zu viele Treffer (über 1000)“ + Hinweis zum Einschränken; Tests 37cb1b8 |

## Behobene FAILs – Nachprüfung (S6)

Alle vier Befunde wurden im Code bzw. README behoben, mit Regressionstests
abgesichert (`tests/acceptance/test_qa_fixes.py`) und am 2026-12-01 live erneut
geprüft. Die Prüfung lief aus dem Arbeitsbaum auf `dfde4ad`; Live-Ausgaben
lagen nur unter `scratch/` und wurden gelöscht.

### FAIL 1 – README-Schnellstart live – OK (nach Fix 893a481 + dfde4ad)

Der Schnellstart öffnet den Text jetzt direkt nach der breiten Ortssuche. Alle
sechs Tool-Befehle liefen im Pseudo-TTY mit Exit 0; `zeige 1` zeigte einen
lesbaren Veröffentlichungstext. Die Watchlist-Zeile nutzt weiterhin das
Beispiel aus der UX-Session.

### FAIL 2 – `zeige` nach leerer letzter Suche – OK (nach Fix f0299e5)

Eine 0-Treffer-Suche speichert weiterhin eine letzte Suche. `zeige 1` meldet
jetzt „letzte Suche enthielt keine Treffer“ mit dem Hinweis, mit anderen
Kriterien erneut zu suchen. Ohne jede letzte Suche bleibt die bisherige
Meldung erhalten.

### FAIL 3 – Suche nur mit Bundesland – OK (nach Fix f23b483)

Ein Bundesland mit höchstens 14 Tagen ist ohne Name, Aktenzeichen oder Register
erlaubt. Live: `--land bw --tage 7` endet mit Exit 0; das Portal meldet für
diese breite Abfrage „zu viele Treffer“, ein Lauf mit `--land hb --tage 7`
liefert 20 Treffer. Die 14-Tage-Grenze bleibt erzwungen (Test mit 15 Tagen).

### FAIL 4 – Fehlertext nennt `–-limit` – OK (nach Fix d568664)

Der Fehlertext lautet jetzt `--limit erwartet eine ganze Zahl`; der Hinweis
`--limit 5` bleibt. Regressionstest prüft beide Zeichenfolgen.

## Weitere Hinweise (keine FAILs)

- Live wurde in keiner Abfrage eine Folgeseite geliefert; das Nachladen ist nur
  über Acceptance-Tests/Fake-Daten belegt.
- Der Cache (10 Minuten) wurde angelegt (Dateien 0600, Ordner 0700), die
  zeitliche Ablauffrist wurde nicht künstlich getestet.
- Die Höflichkeitspause von maximal einem Request pro Sekunde wurde per
  Code-Inspektion geprüft, nicht gemessen.
- `zeige <Aktenzeichen>` ist bewusst bundesweit mehrdeutig; das Verhalten
  (Liste + Exit 2 ohne TTY, `--erster` für Agenten) entspricht der Schnittstelle.

## Abnahme 2026-12-01 (Orchestrator)

Frische Installation per `pipx install --force git+https://github.com/smlfg/insolvenz-cli`, README-Schnellstart und Live-Stichproben (Sitz Heilbronn: 19/19 Sitz/Datum passend; „GmbH“ + Eröffnung: 5/5; ungültiges Land/Limit/Zeitraum: Exit 2 mit Hinweis). Befund: `--land bw --tage 7` lieferte Exit 0 mit 0 Treffern, obwohl das Portal „zu viele Treffer“ meldete (S6 hatte den Hinweis notiert, aber OK gesetzt). Fix 18c0c97 (+ Test 37cb1b8, Doku 4ec9f2e): Exit 2 mit Hinweis. Live-Aktenzeichen und Registernummern in diesem Dokument durch Platzhalter ersetzt.
