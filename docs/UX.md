# UX-Spec: insolvenz

Diese Spec beschreibt die drei wichtigsten Nutzer-Aufgaben für `insolvenz`:
Bekanntmachungen nach Ort oder Firma suchen, einen Veröffentlichungstext lesen
und eine Watchlist auf neue Bekanntmachungen prüfen. Alle Befehle sind so
abtippbar, wie ein Mensch sie im Terminal eingibt. Das Portal ist öffentlich und
read-only; es gibt keinen Login und keine schreibende Web-Aktion.

## Meta

`INSOLVENZ_BASE_URL` zeigt im Test auf den Fake-Server. `INSOLVENZ_HEUTE`
macht die datumsabhängigen Befehle (`--tage`, Watchlist) deterministisch.

```ux-meta
{"tool": "insolvenz",
 "install": "pipx install git+https://github.com/smlfg/insolvenz-cli",
 "base_url_env": "INSOLVENZ_BASE_URL",
 "env": {"INSOLVENZ_HEUTE": "2026-11-30"}}
```

## Sitzungen

### Installation und Suche nach Sitz

Der erste Befehl nach der Installation sucht Bekanntmachungen eines Ortes im
letzten Zeitraum. Die Treffer sind nummeriert, damit der Text direkt mit
`insolvenz zeige 1` geöffnet werden kann.

```ux-session
$ pipx install git+https://github.com/smlfg/insolvenz-cli
< insolvenz
$ insolvenz suche --sitz Heilbronn --land bw --tage 7
< Suche: Sitz/Wohnsitz „Heilbronn“ (Wildcard *), Baden-Württemberg, 24.11.2026–30.11.2026
< 1) 27.11.2026  3 IN 718/25  Heilbronn  Muster GmbH (Heilbronn, Stuttgart HRB 799053)
< 2) 26.11.2026  4 IN 910/18  Heilbronn  Beispiel Handel GmbH (Heilbronn, Stuttgart HRB 743420)
< 3) 25.11.2026  5 IK 612/26  Heilbronn  Testbau UG (haftungsbeschränkt) (Heilbronn, Stuttgart HRB 769195)
< 3 Bekanntmachungen. Text anzeigen: insolvenz zeige 1
! exit 0
```

### Suche nach Firma und Gegenstand

Der Suchbegriff steht positional. Ohne eigene Wildcard ergänzt das Tool
beidseitig `*`, damit auch Registerzusätze wie „GmbH & Co. KG“ gefunden werden.
Der Gegenstand wird per deutschem Namen angegeben, nie als interner Code.

```ux-session
$ insolvenz suche "GmbH" --land bw --gegenstand eroeffnung --tage 7
< Suche: Firma/Name „GmbH“ (Wildcard *), Baden-Württemberg, Gegenstand „Eröffnungen“, 24.11.2026–30.11.2026
< 1) 27.11.2026  3 IN 718/25  Heilbronn  Muster GmbH (Heilbronn, Stuttgart HRB 799053)
< 2) 26.11.2026  4 IN 910/18  Heilbronn  Beispiel Handel GmbH (Heilbronn, Stuttgart HRB 743420)
< 2 Bekanntmachungen. Text anzeigen: insolvenz zeige 1
! exit 0
```

### Veröffentlichungstext anzeigen

Nach einer Suche öffnet `zeige 1` den Text des ersten Treffers. Der Text wird
nicht dauerhaft gespeichert. Ohne TTY und ohne `--erster` gibt `zeige` bei
mehreren Treffern nur die nummerierte Liste aus (Exit 2).

```ux-session
$ insolvenz suche "Muster GmbH" --land bw --tage 7
< Suche: Firma/Name „Muster GmbH“ (Wildcard *), Baden-Württemberg, 24.11.2026–30.11.2026
< 1) 27.11.2026  3 IN 718/25  Heilbronn  Muster GmbH (Heilbronn, Stuttgart HRB 799053)
< 1 Bekanntmachung. Text anzeigen: insolvenz zeige 1
$ insolvenz zeige 1
< 27.11.2026 · 3 IN 718/25 · Insolvenzgericht Heilbronn
< Muster GmbH, Heilbronn (Stuttgart HRB 799053)
< Eröffnung des Insolvenzverfahrens über das Vermögen der Muster GmbH, Musterstraße 1, 74072 Heilbronn.
< - Schuldnerin -
! exit 0
```

### Watchlist anlegen und prüfen

Die Watchlist speichert nur Firma, optional Sitz und einen Hash je gesehener
Bekanntmachung, nie den Veröffentlichungstext. Der erste Lauf meldet den
aktuellen Treffer als neu, der zweite Lauf nichts mehr.

```ux-session
$ insolvenz watch add "Muster GmbH" --sitz Heilbronn
< Watchlist-Eintrag gespeichert: Muster GmbH (Sitz Heilbronn)
$ insolvenz watch list
< 1) Muster GmbH (Sitz Heilbronn)
$ insolvenz watch
< Prüfe 1 Watchlist-Eintrag (letzte 14 Tage, 17.11.2026–30.11.2026) ...
< NEU: 27.11.2026  3 IN 718/25  Heilbronn  Muster GmbH
< 1 neue Bekanntmachung.
$ insolvenz watch
< Prüfe 1 Watchlist-Eintrag (letzte 14 Tage, 17.11.2026–30.11.2026) ...
< Keine neuen Bekanntmachungen.
! exit 0
```

## Lesende Routen

Alle Sitzungen sprechen nur den Fake-Server an. Die Suche ist ein POST auf
dieselbe JSF-Seite, der Detailabruf ein JSF-Ajax-POST; beides ist lesend.

```ux-routes
[{"method":"GET","path":"/ap/suche.jsf","response":"tests/fixtures/ux/suche_formular.html","status":200,"content_type":"text/html; charset=utf-8"},
 {"method":"POST","path":"/ap/suche.jsf","response":"tests/fixtures/ux/ergebnis_muster.html","status":200,"content_type":"text/html; charset=utf-8"},
 {"method":"POST","path":"/ap/ergebnis.jsf","response":"tests/fixtures/ux/detail_muster.xml","status":200,"content_type":"application/xml; charset=utf-8"}]
```

## Formularschritte

Es gibt keine schreibende Aktion und damit keine `ux-formsteps`. Das Absenden
der Suche und das Öffnen eines Veröffentlichungstextes sind lesende Requests.
