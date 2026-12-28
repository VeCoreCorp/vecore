"""GNOME: тяжёлые эффекты и расширения (размытие, тени, эффекты окон) в играх."""
from __future__ import annotations

from core.runner import run
from tweaks.base import Cmd, Tweak, TweakContext

HEAVY = (
    "blur-my-shell@aunetx",
    "burn-my-windows@schneegans.github.com",
    "compiz-windows-effect@hermes83.github.com",
    "dynamic-music-pill@andbal",
    "live-lockscreen@nick-redwill",
)
EN_KEY = "gsettings:org.gnome.shell:enabled-extensions"
DIS_KEY = "gsettings:org.gnome.shell:disabled-extensions"


def _enabled() -> list[str]:
    from .common import parse_strv

    res = run(["gsettings", "get", "org.gnome.shell", "enabled-extensions"])
    return parse_strv(res.stdout) if res.ok else []


def _disabled() -> list[str]:
    from .common import parse_strv

    res = run(["gsettings", "get", "org.gnome.shell", "disabled-extensions"])
    return parse_strv(res.stdout) if res.ok else []


def _installed() -> list[str]:
    res = run(["gnome-extensions", "list"])
    return [line.strip() for line in res.stdout.splitlines() if line.strip()] if res.ok else []


class HeavyExtensionsTweak(Tweak):
    id = "gnome.heavy_extensions"
    category = "visual"
    de = ("gnome",)
    requires = ("gsettings", "gnome-extensions")
    title = {"ru": "Тяжёлые эффекты в играх", "en": "Heavy effects in games"}
    description = {
        "ru": "Отключает размытие, тени и эффекты окон на время игр.",
        "en": "Disables blur, shadows and window effects during games.",
    }
    order = 35

    def _heavy(self) -> list[str]:
        installed = set(_installed())
        return [h for h in HEAVY if h in installed]

    def status(self) -> bool | None:
        heavy = self._heavy()
        if not heavy:
            return None
        return not any(h in _enabled() for h in heavy)

    def commands_apply(self) -> list[Cmd]:
        from .common import format_strv

        heavy = set(self._heavy())
        if not heavy:
            return []
        en, dis = _enabled(), _disabled()
        to_disable = [e for e in en if e in heavy]
        if not to_disable:
            return []
        self.ctx.remember(EN_KEY, en, "gsettings")
        self.ctx.remember(DIS_KEY, dis, "gsettings")
        new_en = [e for e in en if e not in heavy]
        new_dis = list(dict.fromkeys(dis + to_disable))
        return [
            Cmd(["gsettings", "set", "org.gnome.shell", "enabled-extensions", format_strv(new_en)]),
            Cmd(["gsettings", "set", "org.gnome.shell", "disabled-extensions", format_strv(new_dis)]),
        ]

    def commands_disable(self) -> list[Cmd]:
        from .common import format_strv

        heavy = set(self._heavy())
        if not heavy:
            return []
        en, dis = _enabled(), _disabled()
        to_enable = [e for e in dis if e in heavy and e not in en]
        if not to_enable:
            return []
        self.ctx.remember(EN_KEY, en, "gsettings")
        self.ctx.remember(DIS_KEY, dis, "gsettings")
        new_en = list(dict.fromkeys(en + to_enable))
        new_dis = [e for e in dis if e not in heavy]
        return [
            Cmd(["gsettings", "set", "org.gnome.shell", "enabled-extensions", format_strv(new_en)]),
            Cmd(["gsettings", "set", "org.gnome.shell", "disabled-extensions", format_strv(new_dis)]),
        ]

    def commands_revert(self) -> list[Cmd]:
        from .common import format_strv

        if self.ctx.dry_run:
            return []
        en = self.ctx.store.original(EN_KEY)
        dis = self.ctx.store.original(DIS_KEY)
        if not isinstance(en, list):
            return self.commands_disable()
        cmds = [Cmd(["gsettings", "set", "org.gnome.shell", "enabled-extensions", format_strv(en)])]
        if isinstance(dis, list):
            cmds.append(Cmd(["gsettings", "set", "org.gnome.shell", "disabled-extensions", format_strv(dis)]))
        return cmds
