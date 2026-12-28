"""Игры: «Не беспокоить» (скрыть баннеры уведомлений GNOME)."""
from __future__ import annotations

from core.runner import run
from tweaks.base import Cmd, Tweak


class DoNotDisturbTweak(Tweak):
    id = "games.dnd"
    category = "gaming"
    de = ("gnome",)
    requires = ("gsettings",)
    title = {"ru": "Не беспокоить", "en": "Do Not Disturb"}
    description = {
        "ru": "Скрывает всплывающие баннеры уведомлений. В игровом режиме включается сам.",
        "en": "Hides pop-up notification banners. Turns on in games mode.",
    }
    order = 40
    SCHEMA = "org.gnome.desktop.notifications"
    KEY = "show-banners"

    def _raw(self) -> str | None:
        res = run(["gsettings", "get", self.SCHEMA, self.KEY])
        return res.stdout.strip() if res.ok else None

    def _key(self) -> str:
        return f"gsettings:{self.SCHEMA}:{self.KEY}"

    def status(self) -> bool | None:
        raw = self._raw()
        if raw is None:
            return None
        return raw == "false"

    def _remember(self) -> None:
        if not self.ctx.dry_run:
            self.ctx.remember(self._key(), self._raw() or "true", "gsettings")

    def commands_apply(self) -> list[Cmd]:
        self._remember()
        return [Cmd(["gsettings", "set", self.SCHEMA, self.KEY, "false"])]

    def commands_disable(self) -> list[Cmd]:
        self._remember()
        return [Cmd(["gsettings", "set", self.SCHEMA, self.KEY, "true"])]

    def commands_revert(self) -> list[Cmd]:
        if self.ctx.dry_run or not self.ctx.store.has(self._key()):
            return []
        original = self.ctx.store.original(self._key())
        value = original if original in ("true", "false") else "true"
        return [Cmd(["gsettings", "set", self.SCHEMA, self.KEY, value])]
