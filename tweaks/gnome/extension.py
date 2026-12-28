"""Динамический твик для установленного расширения GNOME: gnome.extension:<uuid>."""
from __future__ import annotations

from core.runner import run
from tweaks.base import Cmd, Tweak, TweakContext

EN_KEY = "gsettings:org.gnome.shell:enabled-extensions"


class GnomeExtensionTweak(Tweak):
    dynamic = True
    id = "gnome.extension"
    category = "extensions"
    de = ("gnome",)
    requires = ("gsettings", "gnome-extensions")
    kind = "toggle"
    order = 300
    uuid = ""

    def __init__(self, ctx: TweakContext, uuid: str, name: str | None = None) -> None:
        super().__init__(ctx)
        self.uuid = uuid
        self.id = f"gnome.extension:{uuid}"
        label = name or uuid
        self.title = {"ru": label, "en": label}
        self.description = {
            "ru": "Расширение GNOME. Можно отключить в игровом режиме.",
            "en": "GNOME extension. Can be disabled in games mode.",
        }

    def _enabled(self) -> list[str]:
        from .common import parse_strv

        res = run(["gsettings", "get", "org.gnome.shell", "enabled-extensions"])
        return parse_strv(res.stdout) if res.ok else []

    def status(self) -> bool | None:
        return self.uuid in self._enabled()

    def commands_apply(self) -> list[Cmd]:
        from .common import format_strv

        en = self._enabled()
        self.ctx.remember(EN_KEY, en, "gsettings")
        if self.uuid in en:
            return []
        return [Cmd(["gsettings", "set", "org.gnome.shell", "enabled-extensions", format_strv(list(dict.fromkeys(en + [self.uuid])))])]

    def commands_disable(self) -> list[Cmd]:
        from .common import format_strv

        en = self._enabled()
        self.ctx.remember(EN_KEY, en, "gsettings")
        if self.uuid not in en:
            return []
        return [Cmd(["gsettings", "set", "org.gnome.shell", "enabled-extensions", format_strv([e for e in en if e != self.uuid])])]

    def commands_revert(self) -> list[Cmd]:
        from .common import format_strv

        if self.ctx.dry_run:
            return []
        original = self.ctx.store.original(EN_KEY)
        if isinstance(original, list):
            return [Cmd(["gsettings", "set", "org.gnome.shell", "enabled-extensions", format_strv(original)])]
        return self.commands_disable()
