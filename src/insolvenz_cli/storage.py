"""Config, State und Cache mit restriktiven Rechten."""

from __future__ import annotations

import json
import os
import time
from pathlib import Path

APP = "insolvenz-cli"


def _xdg(name: str, fallback: str) -> Path:
    root = os.environ.get(name)
    if root:
        return Path(root)
    return Path.home() / fallback


def config_dir() -> Path:
    return _xdg("XDG_CONFIG_HOME", ".config") / APP


def state_dir() -> Path:
    return _xdg("XDG_STATE_HOME", ".local/state") / APP


def cache_dir() -> Path:
    return _xdg("XDG_CACHE_HOME", ".cache") / APP


def _ensure_dir(path: Path) -> None:
    path.mkdir(parents=True, exist_ok=True)
    try:
        os.chmod(path, 0o700)
    except OSError:
        pass


def _read_json(path: Path, default):
    try:
        with path.open(encoding="utf-8") as handle:
            data = json.load(handle)
    except (OSError, ValueError):
        return default
    return data if isinstance(data, type(default)) else default


def _write_json(path: Path, data) -> None:
    _ensure_dir(path.parent)
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as handle:
        json.dump(data, handle, ensure_ascii=False, indent=2)
        handle.write("\n")
    try:
        os.chmod(path, 0o600)
    except OSError:
        pass


def load_config() -> dict:
    return _read_json(config_dir() / "config.json", {})


def save_config(config: dict) -> None:
    _write_json(config_dir() / "config.json", config)


def load_state() -> dict:
    data = _read_json(state_dir() / "state.json", {})
    if not isinstance(data.get("watch"), list):
        data["watch"] = []
    return data


def save_state(state: dict) -> None:
    _write_json(state_dir() / "state.json", state)


def cache_read(key: str, max_age: float = 600.0) -> str | None:
    path = cache_dir() / f"{key}.json"
    try:
        with path.open(encoding="utf-8") as handle:
            data = json.load(handle)
    except (OSError, ValueError):
        return None
    if not isinstance(data, dict):
        return None
    try:
        stored = float(data.get("t", 0))
    except (TypeError, ValueError):
        return None
    if time.time() - stored > max_age:
        return None
    body = data.get("body")
    return body if isinstance(body, str) else None


def cache_write(key: str, body: str) -> None:
    try:
        _write_json(cache_dir() / f"{key}.json", {"t": time.time(), "body": body})
    except OSError:
        pass
