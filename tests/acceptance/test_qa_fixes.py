"""Regressionstests für die QA-Befunde aus ``docs/QA.md``."""

from __future__ import annotations

import json
import re
import shlex

from _util import REPO, make_env, run_cli, temp_home, ux_server


def test_limit_fehlertext_nutzt_doppelminus():
    with temp_home() as home:
        env = make_env(home)
        result = run_cli(
            [
                "suche",
                "GmbH",
                "--land",
                "bw",
                "--tage",
                "7",
                "--limit",
                "abc",
                "--json",
            ],
            env,
        )

    output = result.stdout + result.stderr
    assert result.returncode == 2, f"Exit {result.returncode} statt 2:\n{output}"
    data = json.loads(result.stdout)
    assert "--limit" in data["fehler"], output
    assert "–-limit" not in data["fehler"], output
    assert data.get("hinweis"), output


def test_suche_nur_mit_bundesland_und_kurzem_zeitraum():
    with temp_home() as home, ux_server() as server:
        env = make_env(home, server)
        result = run_cli(["suche", "--land", "bw", "--tage", "7", "--json"], env)

    output = result.stdout + result.stderr
    assert result.returncode == 0, f"Exit {result.returncode} statt 0:\n{output}"
    data = json.loads(result.stdout)
    assert data["kriterien"]["land"] == "BW", output
    assert data["anzahl"] >= 1, output


def test_suche_nur_mit_bundesland_bleibt_auf_14_tage_begrenzt():
    with temp_home() as home:
        env = make_env(home)
        result = run_cli(["suche", "--land", "bw", "--tage", "15", "--json"], env)

    output = result.stdout + result.stderr
    assert result.returncode == 2, f"Exit {result.returncode} statt 2:\n{output}"
    data = json.loads(result.stdout)
    assert "14 Tage" in data["fehler"], output
    assert data.get("hinweis"), output


def test_zeige_nach_leerer_suche_nennt_echten_grund():
    with temp_home() as home, ux_server() as server:
        env = make_env(home, server)
        suche = run_cli(
            [
                "suche",
                "NichtVorhandene Firma XYZ",
                "--land",
                "bw",
                "--tage",
                "7",
                "--json",
            ],
            env,
        )
        assert suche.returncode == 0, suche.stdout + suche.stderr
        assert json.loads(suche.stdout)["anzahl"] == 0, suche.stdout

        zeige = run_cli(["zeige", "1", "--json"], env)

    output = zeige.stdout + zeige.stderr
    assert zeige.returncode == 1, f"Exit {zeige.returncode} statt 1:\n{output}"
    data = json.loads(zeige.stdout)
    assert "letzte Suche enthielt keine Treffer" in data["fehler"], output
    assert "keine letzte Suche" not in data["fehler"], output
    assert data.get("hinweis"), output


def test_zeige_ohne_letzte_suche_nennt_fehlende_suche():
    with temp_home() as home:
        env = make_env(home)
        result = run_cli(["zeige", "1", "--json"], env)

    output = result.stdout + result.stderr
    assert result.returncode == 1, f"Exit {result.returncode} statt 1:\n{output}"
    data = json.loads(result.stdout)
    assert "keine letzte Suche" in data["fehler"], output
    assert data.get("hinweis"), output


def _readme_quickstart_commands() -> list[list[str]]:
    text = (REPO / "README.md").read_text(encoding="utf-8")
    match = re.search(r"## Schnellstart.*?```bash\n(.*?)```", text, re.S)
    assert match is not None, "Schnellstart-Block fehlt in README.md"
    commands: list[list[str]] = []
    for line in match.group(1).splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        if re.match(r"^(pipx|pip)\s+install\b", line):
            continue
        commands.append(shlex.split(line))
    return commands


def test_readme_schnellstart_ist_abtippbar_und_laeuft_durch():
    commands = _readme_quickstart_commands()
    assert commands, "Schnellstart enthält keine Befehle"
    assert all(command[0] == "insolvenz" for command in commands), commands

    zeige_index = next(
        index
        for index, command in enumerate(commands)
        if command[1:2] == ["zeige"]
    )
    vorher = commands[zeige_index - 1]
    assert vorher[1:2] == ["suche"], commands
    assert "--sitz" in vorher, (
        "vor `zeige` muss eine breite Ortssuche stehen, damit der Schnellstart "
        f"auch live Treffer liefert: {vorher}"
    )

    with temp_home() as home, ux_server() as server:
        env = make_env(home, server)
        for command in commands:
            result = run_cli(command[1:], env)
            output = result.stdout + result.stderr
            assert result.returncode == 0, (
                f"Exit {result.returncode} bei {' '.join(command)}:\n{output}"
            )
