"""``--json`` wirkt vor und nach jedem Unterkommando, auch im TTY.

Beide Stellungen müssen genau ein parsebares JSON-Objekt liefern. Die
Unterparsers nutzen ``default=argparse.SUPPRESS``, damit der globale Wert nicht
durch einen lokalen Default überschrieben wird.
"""

from __future__ import annotations

import json

import pytest

from _util import make_env, run_cli, run_cli_tty, temp_home, ux_server

CASES = [
    ("suche", ["suche", "--sitz", "Heilbronn", "--land", "bw", "--tage", "7"]),
    ("zeige", ["zeige", "3 IN 718/25"]),
    ("gerichte", ["gerichte", "--land", "bw"]),
    ("watch", ["watch", "list"]),
    ("config", ["config", "land", "bw"]),
]


def _parse_single_json(output: str):
    clean = output.replace("\r\n", "\n").strip()
    return json.loads(clean)


@pytest.mark.parametrize("tty", [False, True], ids=["pipe", "tty"])
@pytest.mark.parametrize("position", ["vor", "nach"])
@pytest.mark.parametrize("name,args", CASES, ids=[case[0] for case in CASES])
def test_json_position(name, args, position, tty):
    if position == "vor":
        command = ["--json"] + list(args)
    else:
        command = list(args) + ["--json"]

    with temp_home() as home, ux_server() as server:
        env = make_env(home, server)
        if tty:
            code, output = run_cli_tty(command, env)
        else:
            result = run_cli(command, env)
            code, output = result.returncode, result.stdout + result.stderr

    data = _parse_single_json(output)
    assert isinstance(data, dict), output
    if name == "gerichte":
        assert code in (0, 3), f"Exit {code}:\n{output}"
    else:
        assert code == 0, f"Exit {code}:\n{output}"
