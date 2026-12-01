"""Regressionstest: „zu viele Treffer“ darf nicht als leere Liste gelten.

Das Portal liefert bei mehr als 1000 Treffern keine Tabellenzeilen, sondern
einen Hinweis im Ergebnislisten-Fieldset. Das Tool muss diesen Fall als
unvollständiges Ergebnis melden (Exit 2), nicht als „0 Treffer“.
"""

from __future__ import annotations

import json

from _util import make_env, run_cli, run_cli_tty, temp_home, ux_server
from ux_spec import Route, UxSpec

FIXTURE = "tests/fixtures/acceptance/zu-viele-treffer.html"


def _too_many_spec() -> UxSpec:
    return UxSpec(
        meta={},
        routes=[
            Route(
                method="GET",
                path="/ap/suche.jsf",
                response="tests/fixtures/ux/suche_formular.html",
            ),
            Route(method="POST", path="/ap/suche.jsf", response=FIXTURE),
        ],
    )


def test_suche_zu_viele_treffer_ist_nutzungsfehler_mit_json():
    with temp_home() as home, ux_server(_too_many_spec()) as server:
        env = make_env(home, server)
        result = run_cli(["suche", "--land", "bw", "--tage", "7", "--json"], env)

    output = result.stdout + result.stderr
    assert result.returncode == 2, f"Exit {result.returncode} statt 2:\n{output}"
    data = json.loads(result.stdout)
    assert "zu viele treffer" in data["fehler"].casefold(), output
    assert data["exit"] == 2, output
    assert data.get("hinweis"), output
    assert "anzahl" not in data, output
    assert "Traceback (most recent call last)" not in output, output


def test_suche_zu_viele_treffer_als_text_auf_dem_terminal():
    with temp_home() as home, ux_server(_too_many_spec()) as server:
        env = make_env(home, server)
        code, output = run_cli_tty(["suche", "--land", "bw", "--tage", "7"], env)

    assert code == 2, f"Exit {code} statt 2:\n{output}"
    assert "zu viele treffer" in output.casefold(), output
    assert "anzahl" not in output, output
    assert "Traceback (most recent call last)" not in output, output


def test_zu_viele_treffer_wird_nicht_als_letzte_suche_gespeichert():
    with temp_home() as home, ux_server(_too_many_spec()) as server:
        env = make_env(home, server)
        suche = run_cli(["suche", "--land", "bw", "--tage", "7", "--json"], env)
        assert suche.returncode == 2, suche.stdout + suche.stderr

        zeige = run_cli(["zeige", "1", "--json"], env)

    output = zeige.stdout + zeige.stderr
    assert zeige.returncode == 1, f"Exit {zeige.returncode} statt 1:\n{output}"
    data = json.loads(zeige.stdout)
    assert "keine letzte Suche" in data["fehler"], output


def test_watch_meldet_zu_viele_treffer():
    with temp_home() as home, ux_server(_too_many_spec()) as server:
        env = make_env(home, server)
        add = run_cli(["watch", "add", "Muster GmbH"], env)
        assert add.returncode == 0, add.stdout + add.stderr

        result = run_cli(["watch", "--json"], env)

    output = result.stdout + result.stderr
    assert result.returncode == 2, f"Exit {result.returncode} statt 2:\n{output}"
    data = json.loads(result.stdout)
    assert "zu viele treffer" in data["fehler"].casefold(), output
    assert data["exit"] == 2, output
    assert "anzahl" not in data, output
