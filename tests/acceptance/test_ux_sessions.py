"""Akzeptanztests aus den ux-sessions in docs/UX.md.

Die Tests starten das Tool als Subprozess gegen den Fake-Server aus
``tests/harness/fake_server.py`` mit den ``ux-routes`` der UX-Spec. Sie laufen
im Pseudo-Terminal, damit die menschenlesbare Ausgabe geprüft wird, nicht das
Agenten-JSON.
"""

from __future__ import annotations

from _util import (
    make_env,
    run_cli_tty,
    temp_home,
    ux_server,
)


def _assert_ok(code, text):
    assert code == 0, f"Exit {code} statt 0:\n{text}"
    assert "Traceback (most recent call last)" not in text, text


def test_session_installation_und_suche_nach_sitz():
    with temp_home() as home, ux_server() as server:
        env = make_env(home, server)
        code, text = run_cli_tty(
            ["suche", "--sitz", "Heilbronn", "--land", "bw", "--tage", "7"], env
        )
    _assert_ok(code, text)
    assert "Heilbronn" in text
    assert "Muster GmbH" in text
    assert "Beispiel Handel GmbH" in text
    assert "3 Bekanntmachungen" in text


def test_session_suche_nach_firma_und_gegenstand():
    with temp_home() as home, ux_server() as server:
        env = make_env(home, server)
        code, text = run_cli_tty(
            ["suche", "GmbH", "--land", "bw", "--gegenstand", "eroeffnung", "--tage", "7"],
            env,
        )
    _assert_ok(code, text)
    assert "Eröffnungen" in text
    assert "Muster GmbH" in text
    assert "Beispiel Handel GmbH" in text
    assert "Testbau UG" not in text
    assert "2 Bekanntmachungen" in text


def test_session_veroeffentlichungstext_anzeigen():
    with temp_home() as home, ux_server() as server:
        env = make_env(home, server)
        code, text = run_cli_tty(
            ["suche", "Muster GmbH", "--land", "bw", "--tage", "7"], env
        )
        _assert_ok(code, text)
        assert "1 Bekanntmachung" in text

        code, text = run_cli_tty(["zeige", "1"], env)
    _assert_ok(code, text)
    assert "3 IN 718/25" in text
    assert "Insolvenzgericht Heilbronn" in text
    assert "Muster GmbH" in text
    assert "Eröffnung des Insolvenzverfahrens" in text


def test_session_watchlist_anlegen_und_pruefen():
    with temp_home() as home, ux_server() as server:
        env = make_env(home, server)

        code, text = run_cli_tty(
            ["watch", "add", "Muster GmbH", "--sitz", "Heilbronn"], env
        )
        _assert_ok(code, text)
        assert "Muster GmbH" in text

        code, text = run_cli_tty(["watch", "list"], env)
        _assert_ok(code, text)
        assert "Muster GmbH" in text

        code, text = run_cli_tty(["watch"], env)
        _assert_ok(code, text)
        assert "NEU" in text
        assert "3 IN 718/25" in text
        assert "1 neue Bekanntmachung" in text

        code, text = run_cli_tty(["watch"], env)
    _assert_ok(code, text)
    assert "Keine neuen Bekanntmachungen" in text
