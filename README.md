# insolvenz-cli

Insolvenzbekanntmachungen der Insolvenzgerichte im Terminal durchsuchen,
Veröffentlichungstexte lesen und eine Watchlist auf neue Bekanntmachungen
prüfen. Das Werkzeug spricht ausschließlich lesend mit dem amtlichen Portal
`neu.insolvenzbekanntmachungen.de`; es gibt keinen Login und keine schreibende
Web-Aktion.

## Schnellstart

```bash
pipx install git+https://github.com/smlfg/insolvenz-cli
insolvenz suche --sitz Heilbronn --land bw --tage 7
insolvenz zeige 1
insolvenz suche "GmbH" --land bw --gegenstand eroeffnung --tage 7
insolvenz watch add "Muster GmbH" --sitz Heilbronn
insolvenz watch list
insolvenz watch
```

Die Treffer sind nummeriert. `insolvenz zeige 1` öffnet den Text des ersten
Treffers der letzten Suche, alternativ per Aktenzeichen:
`insolvenz zeige "3 IN 718/25"`. Mehrdeutige Angaben fragt das Tool im Terminal
nummeriert ab; ohne Terminal gibt es eine Liste und Exit 2, mit `--erster`
wählt es den ersten Treffer.

Bundesland, Gericht und Gegenstand werden per Name angegeben, nie als interne
Codes. Ohne eigene Wildcard ergänzt das Tool beidseitig `*`. Die Basis-URL lässt
sich für Tests über `INSOLVENZ_BASE_URL` überschreiben, das Testdatum über
`INSOLVENZ_HEUTE`.

## Beispiele

```bash
insolvenz suche "Muster GmbH" --land bw --tage 14
insolvenz suche --sitz Heilbronn --gericht Heilbronn --tage 7
insolvenz suche --gegenstand abweisung --land Bayern --von 2026-11-01 --bis 2026-11-14
insolvenz suche --aktenzeichen "3 IN 718/25"
insolvenz suche --register "Stuttgart HRB 799053"
insolvenz suche "GmbH" --land bw --limit 5 --json
insolvenz zeige "3 IN 718/25"
insolvenz gerichte --land bw
insolvenz watch add "Beispiel Handel GmbH" --sitz Heilbronn
insolvenz watch remove "Beispiel Handel GmbH"
```

`--limit` zählt erst nach clientseitiger Filterung und Deduplizierung. Filter
werden vor Sortierung und Limit angewendet; Folgeseiten werden nachgeladen,
falls die Quelle welche liefert.

Meldet das Portal zu viele Treffer (über 1000), endet der Befehl mit Exit 2
statt einer scheinbar leeren Liste. Die Suche lässt sich dann mit `--sitz`,
`--gericht`, einem Namen oder weniger `--tage` einschränken.

## Konfiguration

```bash
insolvenz config land bw
insolvenz config
```

Das Standard-Bundesland liegt in
`${XDG_CONFIG_HOME:-~/.config}/insolvenz-cli/config.json` (Datei 0600, Ordner
0700). Watchlist und letzte Suche liegen unter
`${XDG_STATE_HOME:-~/.local/state}/insolvenz-cli/` und speichern nur Firma,
optional Sitz sowie Aktenzeichen, Datum und Hash je gesehener Bekanntmachung.
Ergebnislisten werden 10 Minuten unter
`${XDG_CACHE_HOME:-~/.cache}/insolvenz-cli/` zwischengespeichert.

## Ausgabe und Exit-Codes

Im Terminal erscheint lesbarer Text. Mit `--json` (vor oder nach dem
Unterkommando) oder wenn stdout kein Terminal ist, gibt das Tool genau ein
JSON-Objekt aus.

| Code | Bedeutung |
|---|---|
| `0` | Erfolg, auch bei leerer Trefferliste |
| `1` | Bekanntmachung nicht gefunden |
| `2` | Aufruf-, Validierungs- oder Konfigurationsfehler |
| `3` | Netz- oder Quellenfehler |
| `4` | Zugriff verweigert bzw. Login nötig (derzeit nicht genutzt) |

Details zu allen Unterkommandos, Optionen und JSON-Feldern stehen in
[`INTERFACE.md`](INTERFACE.md), Zweck und Grenzen in
[`ANFORDERUNGEN.md`](ANFORDERUNGEN.md).

## Rechtliche Hinweise

Die Nutzung richtet sich nach der Insolvenzbekanntmachungsverordnung (InsBekV),
insbesondere § 2 und der dort genannten Zweckbindung. Ohne Namens-, Firmen-,
Aktenzeichen- oder Registerkriterium sind höchstens ein Bundesland und ein
Zeitraum von 14 Tagen zulässig. Keine Massenabfragen, kein Export ganzer
Bundesländer, keine dauerhafte Speicherung von Bekanntmachungstexten. Die
Watchlist speichert nur Aktenzeichen, Datum und einen Hash.

Das Werkzeug ist inoffiziell und nutzt die öffentliche Web-Oberfläche. Es gibt
keine dokumentierte API und keine Garantie auf unveränderte HTML-Strukturen.

## Tests

```bash
python3 tests/harness/ux_check.py . --spec-only
python3 tests/harness/ux_check.py .
python3 tests/harness/ux_session.py .
python3 -m pytest -q tests/acceptance
```

`tests/harness/` wird unverändert aus dem gemeinsamen Harness übernommen und
nicht an das Tool angepasst.

## Lizenz

MIT, Copyright smlfg. Siehe [`LICENSE`](LICENSE).
