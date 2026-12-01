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
