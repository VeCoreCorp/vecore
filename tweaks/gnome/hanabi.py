"""GNOME: живые обои Hanabi — управляет только своим элементом enabled-extensions."""
from __future__ import annotations

from core.runner import run
from tweaks.base import Cmd, Tweak, TweakContext

HANABI = "hanabi-extension@jeffshee.github.io"
EN_KEY = "gsettings:org.gnome.shell:enabled-extensions"


def _enabled() -> list[str]:
    from .common import parse_strv

    res = run(["gsettings", "get", "org.gnome.shell", "enabled-extensions"])
    return parse_strv(res.stdout) if res.ok else []


def _disabled() -> list[str]:
    from .common import parse_strv

    res = run(["gsettings", "get", "org.gnome.shell", "disabled-extensions"])
    return parse_strv(res.stdout) if res.ok else []


class LiveWallpaperTweak(Tweak):
    id = "gnome.hanabi"
    category = "visual"
    de = ("gnome",)
    requires = ("gsettings", "gnome-extensions")
    title = {"ru": "Живые обои Hanabi", "en": "Hanabi live wallpaper"}
    description = {
        "ru": "Видеообои рабочего стола. В играх отключаются, чтобы не тратить GPU.",
        "en": "Video wallpaper. Auto-disabled in games mode to save GPU.",
    }
    order = 30

    def _find(self) -> list[str]:
        exts = _enabled() + _disabled()
        found = [e for e in exts if "hanabi" in e]
        return found or [HANABI]

    def status(self) -> bool | None:
        return bool([e for e in _enabled() if "hanabi" in e])

    def commands_apply(self) -> list[Cmd]:
        from .common import format_strv

        en, dis = _enabled(), _disabled()
        found = self._find()
        self.ctx.remember(EN_KEY, en, "gsettings")
        new_en = list(dict.fromkeys(en + found))
        cmds = [Cmd(["gsettings", "set", "org.gnome.shell", "enabled-extensions", format_strv(new_en)])]
        if any(h in dis for h in found):
            new_dis = [e for e in dis if e not in found]
            self.ctx.remember("gsettings:org.gnome.shell:disabled-extensions", dis, "gsettings")
            cmds.append(Cmd(["gsettings", "set", "org.gnome.shell", "disabled-extensions", format_strv(new_dis)]))
        return cmds

    def commands_disable(self) -> list[Cmd]:
        from .common import format_strv

        en = _enabled()
        self.ctx.remember(EN_KEY, en, "gsettings")
        new_en = [e for e in en if "hanabi" not in e]
        if new_en == en:
            return []
        return [Cmd(["gsettings", "set", "org.gnome.shell", "enabled-extensions", format_strv(new_en)])]

    def commands_revert(self) -> list[Cmd]:
        from .common import format_strv

        if self.ctx.dry_run:
            return []
        original = self.ctx.store.original(EN_KEY)
        if isinstance(original, list):
            return [Cmd(["gsettings", "set", "org.gnome.shell", "enabled-extensions", format_strv(original)])]
        return self.commands_disable()
