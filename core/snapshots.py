"""Снимки исходных значений, история изменений и флаг активной игровой сессии."""
from __future__ import annotations

import json
import os
import tempfile
import time
from pathlib import Path
from typing import Any

from .paths import config_dir, session_flag_path, snapshots_path

HISTORY_LIMIT = 300


def _now() -> float:
    return round(time.time(), 3)


def _atomic_write(path: Path, data: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(prefix=path.name + ".", dir=str(path.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(data)
        os.replace(tmp_name, path)
    except Exception:
        try:
            os.unlink(tmp_name)
        except OSError:
            pass
        raise


class SnapshotStore:
    """Хранит исходное значение каждого ключа до первой правки + журнал действий."""

    def __init__(self, path: Path | None = None) -> None:
        self.path = path or snapshots_path()
        self.data: dict[str, Any] = {"version": 1, "values": {}, "history": []}
        self.load()

    def load(self) -> None:
        try:
            raw = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return
        if isinstance(raw, dict):
            self.data["values"] = raw.get("values") or {}
            self.data["history"] = raw.get("history") or []

    def save(self) -> None:
        _atomic_write(self.path, json.dumps(self.data, ensure_ascii=False, indent=2))

    # --- исходные значения ---------------------------------------------------------
    def has(self, key: str) -> bool:
        return key in self.data["values"]

    def remember(self, key: str, value: Any, *, backend: str = "unknown") -> None:
        """Сохраняет исходное значение только один раз — до первой правки."""
        if key in self.data["values"]:
            return
        self.data["values"][key] = {"value": value, "backend": backend, "saved_at": _now()}
        self.save()

    def original(self, key: str) -> Any:
        return self.data["values"].get(key, {}).get("value")

    def forget(self, key: str) -> None:
        if key in self.data["values"]:
            self.data["values"].pop(key, None)
            self.save()

    def keys(self) -> list[str]:
        return list(self.data["values"].keys())

    # --- журнал ----------------------------------------------------------------------
    def log(self, tweak_id: str, action: str, ok: bool, detail: str = "", command: str = "") -> None:
        entry = {"ts": _now(), "tweak": tweak_id, "action": action, "ok": ok, "detail": detail}
        if command:
            entry["command"] = command
        self.data["history"].append(entry)
        if len(self.data["history"]) > HISTORY_LIMIT:
            self.data["history"] = self.data["history"][-HISTORY_LIMIT:]
        self.save()

    def history(self, limit: int = 50) -> list[dict[str, Any]]:
        return list(reversed(self.data["history"]))[:limit]


# --- флаг активной игровой сессии (crash recovery) --------------------------------
def write_game_session_flag(preset_id: str, tweaks: list[str], reason: str = "games") -> dict[str, Any]:
    data = {"started_at": _now(), "preset": preset_id, "tweaks": list(tweaks), "reason": reason}
    _atomic_write(session_flag_path(), json.dumps(data, ensure_ascii=False, indent=2))
    return data


def clear_game_session_flag() -> None:
    try:
        session_flag_path().unlink()
    except OSError:
        pass


def pending_game_session() -> dict[str, Any] | None:
    try:
        data = json.loads(session_flag_path().read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if isinstance(data, dict) and data.get("tweaks") is not None:
        return data
    return None


# --- режим автоматизации ----------------------------------------------------------
AUTOMATION_MODES = ("advise", "ask", "auto")
AUTOMATION_FILE = "automation.json"


def get_automation_mode() -> str:
    try:
        raw = json.loads((config_dir() / AUTOMATION_FILE).read_text(encoding="utf-8"))
        mode = raw.get("mode", "ask")
    except (OSError, ValueError):
        return "ask"
    return mode if mode in AUTOMATION_MODES else "ask"


def set_automation_mode(mode: str) -> str:
    if mode not in AUTOMATION_MODES:
        raise ValueError(f"unknown automation mode: {mode}")
    _atomic_write(config_dir() / AUTOMATION_FILE, json.dumps({"mode": mode, "updated_at": _now()}, ensure_ascii=False))
    return mode
