# Anforderungen – insolvenz-cli

## Zweck

`insolvenz` macht die amtlichen Insolvenzbekanntmachungen aus
`neu.insolvenzbekanntmachungen.de` im Terminal durchsuchbar. Menschen und
Agenten sollen ohne Browser und ohne Login beantworten können:

- Gibt es zu einer Firma, einem Namen oder einem Ort neue Bekanntmachungen?
- Welche Verfahren wurden in einem Bundesland oder bei einem Gericht eröffnet
  oder mangels Masse abgewiesen?
- Was steht im Veröffentlichungstext einer bestimmten Bekanntmachung?
- Hat sich bei meinen Lieferanten, Kunden oder Vermietern etwas getan?

Das Werkzeug ist ausdrücklich ein Lese-Werkzeug. Es gibt keine Anmeldung, keine
schreibende Web-Aktion und keinen Export ganzer Datenbestände.

## Nutzer-Aufgaben

1. **Suche nach Sitz oder Firma.** Positional ein Name oder Suchbegriff,
   optional Sitz, Bundesland, Gericht, Gegenstand, Aktenzeichen, Register und
   Zeitraum. Treffer werden nummeriert und lesbar ausgegeben.
2. **Veröffentlichungstext lesen.** Nach einer Suche per Nummer oder direkt per
   Aktenzeichen. Mehrdeutige Angaben werden im Terminal zur Auswahl gestellt.
3. **Watchlist prüfen.** Firmen mit optionalem Sitz speichern und regelmäßig
   die Bekanntmachungen der letzten 14 Tage auf neue Einträge prüfen.
4. **Gerichte und Konfiguration.** Gerichte eines Bundeslands auflisten und ein
   Standard-Bundesland dauerhaft setzen.

## Nachfrage

Quelle und Datum: Demand-Gate vom **30.11.2026** (Tool-Brief, GitHub-Suche,
PyPI-Prüfung, Eigenbauten-Recherche).

- GitHub-Suche nach `insolvenzbekanntmachungen`, `insolvenzbekanntmachungen
  mcp` und `insolvenzbekanntmachungen scraper`: 0 installierbare CLI, 0 offener
  MCP-Server.
- PyPI: `insolvenzbekanntmachungen` und `insolvenz-cli` liefern 404.
- Wiederkehrender Bedarf ist durch Eigenbauten belegt:
  - `agapius/Insolvenzradar` (★8, Benachrichtigung),
  - `leander-ms/insolvenzbekanntmachungen` (★4, API),
  - `BR137/Insolvenztool` (05/2026),
  - `savas-grossmann/insolvenz-scraper` (08/2026, prüft Firmenliste),
  - `SamoKarim-dev/Web-Scraper` (08/2026),
  - `tobi-ja/insolvency-Data-` (07/2026),
  - `binarycraft007/insolvenzbekanntmachungen` (09/2026),
  - `ondics/n8n-nodes-insolvenzbekanntmachungen` (n8n-Node, 08/2026),
  - kommerzieller `brsksr`-Apify-Actor (11/2026, kostenpflichtig gehostet).
- Lücke: kein installierbares Such- und Watch-Werkzeug für das Terminal.

## Datenquelle

- Basis-URL: `https://neu.insolvenzbekanntmachungen.de`
- Suchmaske: `GET /ap/suche.jsf`, Absenden per `POST` auf dieselbe JSF-Seite.
  Alle Formularfelder und der `jakarta.faces.ViewState` müssen mitgesendet
  werden.
- Ergebnisliste: HTML-Tabelle `tbl_ergebnis` mit Datum, Aktenzeichen, Gericht,
  Name/Bezeichnung, Sitz/Wohnsitz, Register und Detail-Link.
- Veröffentlichungstext: JSF-Ajax-`POST` auf `/ap/ergebnis.jsf`; der Text steht
  im Hidden-Feld der XML-Antwort.
- Die Basis-URL ist über `INSOLVENZ_BASE_URL` überschreibbar, damit Tests gegen
  einen Fake-Server laufen.

## Grenzen und Annahmen

- **Inoffiziell:** Es gibt keine dokumentierte, stabile API. Das Werkzeug
  bildet die öffentliche Web-Oberfläche nach und kann bei Portaländerungen
  brechen.
- **Nur lesend live getestet:** Suchmaske und Detailabruf wurden am 30.11.2026
  mit lesenden Requests erkundet (kein Captcha, kein Cloudflare, kein Login).
  Es gibt keine schreibende Aktion.
- **Rechtliche Grenzen (InsBekV § 2):** Ohne Namens-/Firmen-, Aktenzeichen- oder
  Registerkriterium sind höchstens ein Bundesland und 14 Tage zulässig. Das
  Werkzeug erzwingt diese Grenze und gibt Portal-Fehlermeldungen verständlich
  weiter, statt sie zu umgehen.
- **Datenschutz:** Keine Massenabfragen, kein Export ganzer Bundesländer, keine
  dauerhafte Speicherung von Bekanntmachungstexten. Die Watchlist speichert nur
  Firma, optional Sitz sowie Aktenzeichen, Datum und Hash je gesehener
  Bekanntmachung. Fixtures und Beispiele enthalten nur synthetische Firmen.
- **Keine Paginierung im Live-Portal gefunden:** Alle Treffer standen auf einer
  Seite. `--limit` greift daher nach Deduplizierung und clientseitiger
  Filterung; falls die Quelle künftig Folgeseiten liefert, werden diese
  nachgeladen.
- **Höflichkeit:** eigener User-Agent mit Repo-URL, maximal ein Request pro
  Sekunde, Ergebnislisten-Cache für 10 Minuten.
