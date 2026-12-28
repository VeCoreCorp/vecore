"""KDE Plasma 6: общий слой kwriteconfig6/kreadconfig6 + qdbus reconfigure."""
from __future__ import annotations

from core.runner import run, which
from tweaks.base import Cmd, Tweak, TweakContext


def kread(file: str, group: str, key: str) -> str | None:
    if not which("kreadconfig6"):
        return None
    res = run(["kreadconfig6", "--file", file, "--group", group, "--key", key])
    return res.stdout.strip() if res.ok else None


def kset(file: str, group: str, key: str, value: str) -> Cmd:
    return Cmd(["kwriteconfig6", "--file", file, "--group", group, "--key", key, value])


def kwin_reconfigure(steps: list[Cmd]) -> list[Cmd]:
    for binary in ("qdbus6", "qdbus"):
        if which(binary):
            return list(steps) + [Cmd([binary, "org.kde.KWin", "/KWin", "reconfigure"], optional=True)]
    return list(steps)


class KdeTweak(Tweak):
    file = "kwinrc"
    group = "Plugins"
    key = ""
    value_on = "true"
    value_off = "false"
    de = ("kde",)
    requires = ("kwriteconfig6",)
    category = "visual"

    def __init__(self, ctx: TweakContext) -> None:
        super().__init__(ctx)
        self.current = kread(self.file, self.group, self.key)

    def _key(self) -> str:
        return f"kde:{self.file}:{self.group}:{self.key}"

    def status(self) -> bool | None:
        if self.current is None:
            return None
        return self.current.lower() in ("true", "1", self.value_on.lower())

    def _remember(self) -> None:
        if not self.ctx.dry_run:
            self.ctx.remember(self._key(), self.current if self.current is not None else self.value_on, "kwriteconfig6")

    def commands_apply(self) -> list[Cmd]:
        self._remember()
        return kwin_reconfigure([kset(self.file, self.group, self.key, self.value_on)])

    def commands_disable(self) -> list[Cmd]:
        self._remember()
        return kwin_reconfigure([kset(self.file, self.group, self.key, self.value_off)])

    def commands_revert(self) -> list[Cmd]:
        if self.ctx.dry_run or not self.ctx.store.has(self._key()):
            return []
        return kwin_reconfigure([kset(self.file, self.group, self.key, str(self.ctx.store.original(self._key())))])
