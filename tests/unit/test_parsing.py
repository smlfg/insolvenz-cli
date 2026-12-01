"""Unit-Tests für Formular-, Ergebnis- und Detailparser (ohne Netz)."""

from __future__ import annotations

import datetime as dt
from pathlib import Path

from insolvenz_cli.client import extract_detail_text
from insolvenz_cli.htmlparse import (
    has_too_many_hits,
    parse_results,
    parse_search_form,
)
from insolvenz_cli.search import (
    Criteria,
    apply_criteria,
    dedupe_key,
    make_matcher,
    normalize_row,
)

FIXTURES = Path(__file__).resolve().parents[1] / "fixtures" / "ux"
ACCEPTANCE = Path(__file__).resolve().parents[1] / "fixtures" / "acceptance"


def _form():
    text = (FIXTURES / "suche_formular.html").read_text(encoding="utf-8")
    form = parse_search_form(text)
    assert form is not None
    return form


def test_formular_hat_alle_felder_und_defaults():
    form = _form()
    assert form.action == "/ap/suche.jsf"
    assert form.fields["jakarta.faces.ViewState"] == "fixture-viewstate"
    bundesland = form.select_name("bundesland")
    assert bundesland is not None
    assert form.fields[bundesland] == "NO_CODE"
    labels = [label for _value, label in form.selects[bundesland]]
    assert "Baden-Württemberg" in labels
    assert form.input_name("datumVon") is not None


def test_ergebnisliste_parst_zeilen_und_detailformular():
    text = (FIXTURES / "ergebnis_muster.html").read_text(encoding="utf-8")
    rows, next_href = parse_results(text)
    assert len(rows) == 4
    assert rows[0]["datum"] == "27.11.2026"
    assert rows[0]["aktenzeichen"] == "3 IN 718/25"
    assert rows[0]["schuldner"] == "Muster GmbH"
    assert rows[0]["detail"]["action"] == "/ap/ergebnis.jsf"
    assert "jakarta.faces.ViewState" in rows[0]["detail"]["fields"]
    assert next_href is None


def test_zu_viele_treffer_wird_erkannt():
    text = (ACCEPTANCE / "zu-viele-treffer.html").read_text(encoding="utf-8")
    assert has_too_many_hits(text)
    rows, next_href = parse_results(text)
    assert rows == []
    assert next_href is None


def test_zu_viele_treffer_wird_auch_am_text_erkannt():
    assert has_too_many_hits(
        "<p>Ihre Suche ergab zu viele Treffer. Bitte einschränken.</p>"
    )
    normal = (FIXTURES / "ergebnis_muster.html").read_text(encoding="utf-8")
    assert not has_too_many_hits(normal)


def test_folgeseite_wird_erkannt():
    text = (ACCEPTANCE / "seite1.html").read_text(encoding="utf-8")
    rows, next_href = parse_results(text)
    assert len(rows) == 3
    assert next_href == "/ap/suche.jsf?seite=2"


def test_detailtext_wird_entschluesselt():
    text = (FIXTURES / "detail_muster.xml").read_text(encoding="utf-8")
    detail = extract_detail_text(text)
    assert "Eröffnung des Insolvenzverfahrens" in detail
    assert "Insolvenzgericht Heilbronn" in detail
    assert "&#10;" not in detail


def test_kriterien_setzen_formular_und_filter():
    form = _form()
    crit = Criteria(
        name="Muster GmbH",
        sitz="Heilbronn",
        land_code="BW",
        land_name="Baden-Württemberg",
        gericht="Heilbronn",
        gegenstand_key="eroeffnung",
        gegenstand_name="Eröffnungen",
        aktenzeichen=None,
        register=None,
        von=dt.date(2026, 11, 24),
        bis=dt.date(2026, 11, 30),
        limit=20,
    )
    apply_criteria(form, crit)

    assert form.fields[form.select_name("bundesland")] == "BW"
    assert form.fields[form.input_name("firmaNachName")] == "*Muster GmbH*"
    assert form.fields[form.input_name("sitzWohnsitz")] == "*Heilbronn*"
    assert form.fields[form.input_name("datumVon")] == "2026-11-24"
    assert form.fields[form.input_name("datumBis")] == "2026-11-30"

    text = (FIXTURES / "ergebnis_muster.html").read_text(encoding="utf-8")
    rows, _ = parse_results(text)
    items = [normalize_row(row) for row in rows]
    matcher = make_matcher(crit)
    matched = {dedupe_key(item): item for item in items if matcher(item)}
    assert len(matched) == 1
    assert next(iter(matched.values()))["schuldner"] == "Muster GmbH"


def test_duplikate_haben_denselben_schluessel():
    text = (FIXTURES / "ergebnis_muster.html").read_text(encoding="utf-8")
    rows, _ = parse_results(text)
    first = normalize_row(rows[0])
    second = normalize_row(rows[1])
    assert dedupe_key(first) == dedupe_key(second)
    assert dedupe_key(first) != dedupe_key(normalize_row(rows[2]))


def test_ungueltige_basis_url_ist_nutzungsfehler():
    import pytest
    from insolvenz_cli.client import PortalClient
    from insolvenz_cli.errors import UsageError

    with pytest.raises(UsageError):
        PortalClient("ftp://example.invalid")


def test_fehlendes_bundesland_im_formular_ist_nutzungsfehler():
    import pytest
    from insolvenz_cli.errors import UsageError

    form = _form()
    crit = Criteria(
        name=None,
        sitz=None,
        land_code="HE",
        land_name="Hessen",
        gericht=None,
        gegenstand_key=None,
        gegenstand_name=None,
        aktenzeichen=None,
        register=None,
        von=dt.date(2026, 11, 24),
        bis=dt.date(2026, 11, 30),
        limit=20,
    )
    with pytest.raises(UsageError):
        apply_criteria(form, crit)


def test_ajax_antwort_liefert_gerichtsoptionen():
    from insolvenz_cli.htmlparse import parse_select_options

    xml = """<partial-response><changes><update id="frm_suche:lsi_insolvenzgerichte"><![CDATA[
    <select id="frm_suche:lsi_insolvenzgerichte:codelist:scl_insolvenzgericht:mysom"
            name="frm_suche:lsi_insolvenzgerichte:codelist:scl_insolvenzgericht:mysom">
      <option value="NO_CODE">-- Alle Insolvenzgerichte --</option>
      <option value="B2303">Heilbronn</option>
      <option value="B2609">Stuttgart</option>
    </select>]]></update></changes></partial-response>"""
    name, options = parse_select_options(xml, "insolvenzgericht")
    assert name and name.endswith("mysom")
    assert ("B2303", "Heilbronn") in options
    assert len(options) == 3
