"""Автопилот VECORE: игры/Steam/полноэкранные окна, батарея, гистерезис 3–5 с.

- задержка против мигания при Alt+Tab (по умолчанию 4 с);
- falcond (Nobara): профиль питания не перетирается;
- флаг активной игровой сессии пишется перед входом в игры и снимается при выходе;
- реакция на батарею: лёгкий набор поверх пресета «Обычный» (без живых обоев и
  размытия, питание power-saver) при отключении зарядки и возврат «Обычного»
  после подключения кабеля.
"""
from __future__ import annotations

import json
import os
import signal
import time
from pathlib import Path
from typing import Any

from .engine import Engine
from .facts import scan as scan_facts
from .paths import autopilot_config_path
from .presets import Preset, PresetManager
from .snapshots import (
    clear_game_session_flag,
    get_automation_mode,
    pending_game_session,
    write_game_session_flag,
)

DEFAULT_WATCH = ("steam", "steamwebhelper", "lutris", "heroic", "gamescope", "proton")
DEFAULT_HYSTERESIS = 4.0
# Лёгкий набор на батарее: базовый пресет normal + эти переопределения.
BATTERY_OVERRIDES: dict[str, Any] = {
    "gnome.hanabi": False,          # живые обои не грузят GPU/декодер
    "gnome.heavy_extensions": False,
    "kde.blur": False,
    "games.dnd": False,
    "games.power_profile": "power-saver",
    "games.proton_wayland": False,
}


def load_config() -> dict[str, Any]:
    try:
        raw = json.loads(autopilot_config_path().read_text(encoding="utf-8"))
        return raw if isinstance(raw, dict) else {}
    except (OSError, ValueError):
        return {}


def save_config(cfg: dict[str, Any]) -> None:
    p = autopilot_config_path()
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(cfg, ensure_ascii=False, indent=2), encoding="utf-8")


def _proc_names() -> set[str]:
    names: set[str] = set()
    try:
        entries = list(Path("/proc").iterdir())
    except OSError:
        return names
    for entry in entries:
        if not entry.name.isdigit():
            continue
        try:
            names.add((entry / "comm").read_text(encoding="utf-8").strip().lower())
        except OSError:
            continue
    return names


def running_game(watch: dict[str, str] | None = None) -> str | None:
    candidates = {**{w: w for w in DEFAULT_WATCH}, **(watch or {})}
    procs = _proc_names()
    for proc, label in candidates.items():
        if proc.lower() in procs:
            return label
    return None


def fullscreen_app() -> str | None:
    """Полноэкранное окно там, где это доступно без X11-костылей.

    На Wayland без порталов/расширений недоступно — возвращаем None и полагаемся
    на список процессов; на X11 используется xdotool, если он установлен.
    """
    if (os.environ.get("XDG_SESSION_TYPE") or "").lower() != "x11":
        return None
    from .runner import run, which

    if not which("xdotool"):
        return None
    res = run(["xdotool", "getactivewindow", "getwindowgeometry", "--shell"])
    if not res.ok:
        return None
    w = h = 0
    for line in res.stdout.splitlines():
        if line.startswith("WIDTH="):
            w = int(line.split("=", 1)[1] or 0)
        elif line.startswith("HEIGHT="):
            h = int(line.split("=", 1)[1] or 0)
    if w >= 1920 and h >= 1080:
        return "fullscreen"
    return None


def _falcond_present(facts: Any) -> bool:
    return bool(getattr(facts, "falcond", False) or getattr(facts, "falcond_running", False))


def _disable_in_game_flags() -> list[str]:
    try:
        from .installer import load_disable_in_game

        return load_disable_in_game()
    except Exception:  # noqa: BLE001
        return []


class Autopilot:
    def __init__(self, env: Any, dry_run: bool = False, cfg: dict[str, Any] | None = None) -> None:
        self.env = env
        self.dry_run = dry_run
        self.cfg = cfg if cfg is not None else load_config()
        self.engine = Engine(env, dry_run=dry_run)
        self.manager = PresetManager()
        self.games_preset = self.cfg.get("games_preset", "games")
        self.normal_preset = self.cfg.get("normal_preset", "normal")
        self.battery_preset = self.cfg.get("battery_preset", "normal")
        self.battery_auto = bool(self.cfg.get("battery_auto", True))
        self.hysteresis = float(self.cfg.get("hysteresis", DEFAULT_HYSTERESIS))
        self.watch = self.cfg.get("watch") or {}
        self.in_game = False
        self.in_battery_mode = False

    def battery_spec(self) -> Preset | None:
        """Лёгкий набор на батарее: normal + BATTERY_OVERRIDES."""
        base = self.manager.get(self.battery_preset) or self.manager.get(self.normal_preset)
        if base is None:
            return None
        return Preset(
            id="battery",
            name={"ru": "Батарея", "en": "Battery"},
            description={
                "ru": "Лёгкий набор на батарее: без живых обоев и размытия, питание power-saver.",
                "en": "Light set on battery: no live wallpaper or blur, power-saver profile.",
            },
            tweaks={**base.tweaks, **BATTERY_OVERRIDES},
        )

    def detect(self) -> tuple[str, str | None]:
        proc = running_game(self.watch) or fullscreen_app()
        if proc:
            return "game", proc
        facts = scan_facts(self.env)
        if (self.battery_auto and self.battery_spec() is not None
                and facts.hardware.battery and facts.hardware.on_battery):
            return "battery", "on-battery"
        return "normal", None

    def _apply_named(self, preset_id: str, *, skip: set[str] | None = None) -> list[Any]:
        preset = self.manager.get(preset_id)
        if not preset:
            return []
        return self.engine.apply_preset(preset, skip=skip)

    def enter_game(self, reason: str = "game") -> None:
        facts = scan_facts(self.env)
        skip = {"games.power_profile", "power.profile"} if _falcond_present(facts) else None
        preset = self.manager.get(self.games_preset)
        if not self.dry_run:
            write_game_session_flag(self.games_preset, list(preset.tweaks) if preset else [], reason=reason)
        self._apply_named(self.games_preset, skip=skip)
        flags = _disable_in_game_flags()
        if flags and self.env.desktop == "gnome" and not self.dry_run:
            from .installer import apply_gnome_extensions_staged

            apply_gnome_extensions_staged({u: False for u in flags})
        self.in_game = True

    def leave_game(self) -> None:
        self._apply_named(self.normal_preset)
        if not self.dry_run:
            clear_game_session_flag()
        self.in_game = False

    def enter_battery(self) -> None:
        preset = self.battery_spec()
        if preset is None:
            return
        facts = scan_facts(self.env)
        skip = {"games.power_profile", "power.profile"} if _falcond_present(facts) else None
        self.engine.apply_preset(preset, skip=skip)
        self.in_battery_mode = True

    def leave_battery(self) -> None:
        self._apply_named(self.normal_preset)
        self.in_battery_mode = False

    def tick(self, desired: str, reason: str | None) -> None:
        if desired == "game" and not self.in_game:
            if self.in_battery_mode:
                self.leave_battery()
            self.enter_game(reason or "game")
        elif desired == "battery" and not self.in_game and not self.in_battery_mode:
            self.enter_battery()
        elif desired == "normal":
            if self.in_game:
                self.leave_game()
            elif self.in_battery_mode:
                self.leave_battery()


def _current(pilot: Autopilot) -> str:
    if pilot.in_game:
        return "game"
    if pilot.in_battery_mode:
        return "battery"
    return "normal"


def run_daemon(env: Any, dry_run: bool = False, once: bool = False) -> int:
    stop = {"flag": False}

    def _stop(*_a: Any) -> None:
        stop["flag"] = True

    signal.signal(signal.SIGINT, _stop)
    signal.signal(signal.SIGTERM, _stop)

    cfg = load_config()
    interval = float(cfg.get("interval", 2))
    pilot = Autopilot(env, dry_run=dry_run, cfg=cfg)

    pending = pending_game_session()
    if pending and not dry_run and get_automation_mode() == "auto":
        pilot.engine.revert_all()
        clear_game_session_flag()

    pending_state: str | None = None
    pending_since = 0.0
    last_desired = "normal"

    while not stop["flag"]:
        desired, reason = pilot.detect()
        if once:
            pilot.tick(desired, reason)
            break
        if desired != last_desired:
            pending_state = desired
            pending_since = time.time()
            last_desired = desired
        if pending_state == desired and desired != _current(pilot):
            if time.time() - pending_since >= pilot.hysteresis:
                pilot.tick(desired, reason)
                pending_state = None
        deadline = time.time() + interval
        while time.time() < deadline and not stop["flag"]:
            time.sleep(0.25)
    return 0
