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
insolvenz suche "GmbH" --land bw --gegenstand eroeffnung --tage 7
insolvenz zeige 1
insolvenz watch add "Muster GmbH" --sitz Heilbronn
insolvenz watch
```

Die Treffer sind nummeriert. `insolvenz zeige 1` öffnet den Text des ersten
Treffers der letzten Suche, alternativ per Aktenzeichen:
`insolvenz zeige "3 IN 718/25"`. Die Watchlist speichert nur Firma, optional
Sitz und einen Hash je gesehener Bekanntmachung; der Veröffentlichungstext wird
nicht dauerhaft gespeichert.

Bundesland, Gericht und Gegenstand werden per Name angegeben, nie als interne
Codes. Ohne eigene Wildcard ergänzt das Tool beidseitig `*`. Die Basis-URL lässt
sich für Tests über `INSOLVENZ_BASE_URL` überschreiben, das Testdatum über
`INSOLVENZ_HEUTE`.

## Rechtliche Hinweise

Die Nutzung richtet sich nach der Insolvenzbekanntmachungsverordnung (InsBekV),
insbesondere § 2 und der dort genannten Zweckbindung. Ohne Namens-, Firmen-,
Aktenzeichen- oder Registerkriterium sind höchstens ein Bundesland und ein
Zeitraum von 14 Tagen zulässig. Keine Massenabfragen, kein Export ganzer
Bundesländer, keine dauerhafte Speicherung von Bekanntmachungstexten. Die
Watchlist speichert nur Aktenzeichen, Datum und einen Hash.

## Tests

```bash
python3 tests/harness/ux_check.py . --spec-only
python3 tests/harness/ux_check.py .
python3 tests/harness/ux_session.py .
```

`tests/harness/` wird unverändert aus dem gemeinsamen Harness übernommen und
nicht an das Tool angepasst.
