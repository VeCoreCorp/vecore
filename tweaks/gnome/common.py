"""Общий слой GNOME: gsettings get/set, разбор списков, базовые классы твиков."""
from __future__ import annotations

import ast

from core.runner import run
from tweaks.base import Cmd, Tweak, TweakContext


def parse_strv(raw: str) -> list[str]:
    text = (raw or "").strip()
    if text.startswith("@as "):
        text = text[4:].strip()
    if not text:
        return []
    try:
        val = ast.literal_eval(text)
        if isinstance(val, (list, tuple)):
            return [str(v) for v in val]
    except (ValueError, SyntaxError):
        pass
    return []


def format_strv(items: list[str]) -> str:
    return "[" + ", ".join(f"'{i}'" for i in items) + "]"


def gsettings_get(schema: str, key: str) -> str | None:
    res = run(["gsettings", "get", schema, key])
    if not res.ok:
        return None
    return _unwrap(res.stdout.strip())


def _unwrap(raw: str) -> str:
    raw = raw.strip()
    if raw.startswith("@as "):
        raw = raw[4:]
    if raw.startswith("[") and raw.endswith("]"):
        return raw
    if raw.startswith("'") and raw.endswith("'"):
        return raw[1:-1].replace("\\'", "'")
    return raw


def gsettings_cmd(schema: str, key: str, value: str) -> Cmd:
    return Cmd(["gsettings", "set", schema, key, value], label=f"{schema} {key} = {value}")


class GSettingsToggle(Tweak):
    schema: str = ""
    key: str = ""
    de = ("gnome",)
    requires = ("gsettings",)
    category = "visual"

    def __init__(self, ctx: TweakContext) -> None:
        super().__init__(ctx)
        self.current = gsettings_get(self.schema, self.key)

    def _snapshot_key(self) -> str:
        return f"gsettings:{self.schema}:{self.key}"

    def status(self) -> bool | None:
        return self.current == "true"

    def _remember(self) -> None:
        if not self.ctx.dry_run:
            self.ctx.remember(
                self._snapshot_key(),
                "true" if self.current is None else self.current,
                "gsettings",
            )

    def commands_apply(self) -> list[Cmd]:
        self._remember()
        return [gsettings_cmd(self.schema, self.key, "true")]

    def commands_disable(self) -> list[Cmd]:
        self._remember()
        return [gsettings_cmd(self.schema, self.key, "false")]

    def commands_revert(self) -> list[Cmd]:
        if self.ctx.dry_run or not self.ctx.store.has(self._snapshot_key()):
            return []
        original = self.ctx.store.original(self._snapshot_key())
        if original not in ("true", "false"):
            return []
        return [gsettings_cmd(self.schema, self.key, original)]


class GSettingsChoice(Tweak):
    schema: str = ""
    key: str = ""
    de = ("gnome",)
    requires = ("gsettings",)
    category = "visual"
    kind = "choice"
    options: list[str] = []
    values: dict[str, str] = {}

    def __init__(self, ctx: TweakContext) -> None:
        super().__init__(ctx)
        self.current = gsettings_get(self.schema, self.key)

    def _snapshot_key(self) -> str:
        return f"gsettings:{self.schema}:{self.key}"

    def status(self) -> str | None:
        for name, val in self.values.items():
            if val == self.current:
                return name
        return None

    def commands_set(self, name: str) -> list[Cmd]:
        val = self.values.get(name)
        if val is None:
            return []
        if not self.ctx.dry_run:
            self.ctx.remember(self._snapshot_key(), self.current or "", "gsettings")
        return [gsettings_cmd(self.schema, self.key, val)]

    def commands_apply(self) -> list[Cmd]:
        target = self.options[0] if self.options else next(iter(self.values), "")
        return self.commands_set(target)

    def commands_disable(self) -> list[Cmd]:
        return []

    def commands_revert(self) -> list[Cmd]:
        if self.ctx.dry_run or not self.ctx.store.has(self._snapshot_key()):
            return []
        original = self.ctx.store.original(self._snapshot_key())
        if original is None:
            return []
        return [gsettings_cmd(self.schema, self.key, str(original))]
