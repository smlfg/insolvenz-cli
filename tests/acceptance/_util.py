"""Gemeinsame Helfer für die Akzeptanztests (nur Standardbibliothek)."""

from __future__ import annotations

import os
import shlex
import shutil
import subprocess
import sys
import tempfile
from contextlib import contextmanager
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
HARNESS = REPO / "tests" / "harness"
SCRATCH_TMP = REPO / "scratch" / "tmp"

if str(HARNESS) not in sys.path:
    sys.path.insert(0, str(HARNESS))

from fake_server import FakeServer  # noqa: E402
from ux_session import PtySession, strip_ansi  # noqa: E402
from ux_spec import parse  # noqa: E402


def ux_spec():
    spec = parse(REPO / "docs" / "UX.md")
    if spec.errors:
        raise RuntimeError("docs/UX.md ist ungültig: " + "; ".join(spec.errors))
    return spec


def cli_argv() -> list[str]:
    override = os.environ.get("INSOLVENZ_CLI_CMD", "").strip()
    if override:
        return shlex.split(override)
    for base in (REPO / "src", REPO):
        for module in ("insolvenz_cli", "insolvenz"):
            if (base / module / "__main__.py").is_file():
                return [sys.executable, "-m", module]
    executable = shutil.which("insolvenz")
    if executable:
        return [executable]
    return [sys.executable, "-m", "insolvenz_cli"]


@contextmanager
def temp_home():
    SCRATCH_TMP.mkdir(parents=True, exist_ok=True)
    home = Path(tempfile.mkdtemp(prefix="acceptance-home-", dir=SCRATCH_TMP))
    try:
        yield home
    finally:
        shutil.rmtree(home, ignore_errors=True)


def make_env(home: Path, server: FakeServer | None = None) -> dict[str, str]:
    env = dict(os.environ)
    parts = [str(REPO / "src"), str(REPO)]
    if env.get("PYTHONPATH"):
        parts.append(env["PYTHONPATH"])
    env["PYTHONPATH"] = os.pathsep.join(parts)
    env["HOME"] = str(home)
    env["XDG_CONFIG_HOME"] = str(home / "config")
    env["XDG_STATE_HOME"] = str(home / "state")
    env["XDG_CACHE_HOME"] = str(home / "cache")
    env["INSOLVENZ_HEUTE"] = "2026-11-30"
    env["INSOLVENZ_BASE_URL"] = (
        server.base_url if server is not None else "http://127.0.0.1:9"
    )
    env["NO_COLOR"] = "1"
    env["TERM"] = "dumb"
    env["PYTHONUNBUFFERED"] = "1"
    return env


def run_cli(args: list[str], env: dict[str, str], timeout: float = 30.0):
    return subprocess.run(
        cli_argv() + list(args),
        cwd=str(REPO),
        env=env,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        timeout=timeout,
    )


def run_cli_tty(args: list[str], env: dict[str, str], timeout: float = 30.0):
    session = PtySession(cli_argv() + list(args), env=env, cwd=REPO)
    code = session.wait_exit(timeout)
    text = strip_ansi(session.transcript).replace("\r\n", "\n").replace("\r", "\n")
    session.close()
    return code, text


def ux_server(spec=None) -> FakeServer:
    return FakeServer(spec or ux_spec(), REPO)
