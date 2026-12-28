"""Игры: запуск через нативный Wayland в Proton (PROTON_ENABLE_WAYLAND=1)."""
from __future__ import annotations

from core.paths import config_base
from core.runner import which
from tweaks.base import PyCmd, Tweak

ENV_DIR = config_base() / "environment.d"
ENV_FILE = ENV_DIR / "60-vecore-proton.conf"
MARKER = "PROTON_ENABLE_WAYLAND=1"


class ProtonWaylandTweak(Tweak):
    id = "games.proton_wayland"
    category = "gaming"
    de = ("any",)
    title = {"ru": "Proton через нативный Wayland", "en": "Proton on native Wayland"}
    description = {
        "ru": "Добавляет PROTON_ENABLE_WAYLAND=1 для Steam Proton (нужен перезаход в сессию).",
        "en": "Adds PROTON_ENABLE_WAYLAND=1 for Steam Proton (requires re-login).",
    }
    order = 60

    @classmethod
    def available(cls, env) -> bool:
        return bool(getattr(env, "is_wayland", False) or which("steam"))

    def status(self) -> bool | None:
        try:
            return ENV_FILE.exists() and MARKER in ENV_FILE.read_text(encoding="utf-8")
        except OSError:
            return False

    def _apply(self) -> tuple[bool, str]:
        ENV_DIR.mkdir(parents=True, exist_ok=True)
        ENV_FILE.write_text(f"# vecore\n{MARKER}\n", encoding="utf-8")
        return True, f"wrote {ENV_FILE.name}"

    def _remove(self) -> tuple[bool, str]:
        try:
            if ENV_FILE.exists():
                ENV_FILE.unlink()
                return True, f"removed {ENV_FILE.name}"
            return True, "nothing to remove"
        except OSError as exc:
            return False, str(exc)

    def commands_apply(self) -> list:
        return [PyCmd(f"write {MARKER} → {ENV_FILE}", self._apply)]

    def commands_disable(self) -> list:
        return [PyCmd(f"remove {ENV_FILE}", self._remove)]

    def commands_revert(self) -> list:
        return [PyCmd(f"remove {ENV_FILE}", self._remove)]
