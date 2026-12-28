"""Базовый класс твика VECORE: 1 файл = 1 твик.

Твик объявляет id, category, de, requires (проверка через shutil.which) и
реализует status(), а также команды. Публичный API:
    status()
    preview_commands(value) -> list[str]
    apply(value) -> ApplyReport
    revert(backup_value=None) -> ApplyReport
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, ClassVar

from core.runner import quote, run, which

CATEGORIES = ("general", "visual", "extensions", "power", "gaming", "audio")


@dataclass
class Cmd:
    argv: list[str]
    label: str = ""
    optional: bool = False

    def describe(self) -> str:
        return quote(self.argv)

    def execute(self) -> tuple[bool, str]:
        if self.optional and not which(self.argv[0]):
            return True, "skipped (not installed)"
        res = run(self.argv)
        return res.ok, res.text


@dataclass
class PyCmd:
    """Шаг на Python (файлы) с описанием для dry-run."""

    description: str
    func: Any
    optional: bool = False

    def describe(self) -> str:
        return self.description

    def execute(self) -> tuple[bool, str]:
        try:
            return self.func()
        except Exception as exc:  # noqa: BLE001
            return False, str(exc)


@dataclass
class TweakContext:
    env: Any
    store: Any
    dry_run: bool = False

    def remember(self, key: str, value: Any, backend: str = "unknown") -> None:
        if not self.dry_run:
            self.store.remember(key, value, backend=backend)


@dataclass
class ApplyReport:
    ok: bool = True
    applied: list[str] = field(default_factory=list)
    skipped: list[str] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)


class Tweak:
    id: ClassVar[str] = ""
    category: ClassVar[str] = "visual"
    de: ClassVar[tuple[str, ...]] = ("any",)
    kind: ClassVar[str] = "toggle"  # toggle | choice | action
    options: ClassVar[list[str]] = []
    requires: ClassVar[tuple[str, ...]] = ()
    title: ClassVar[dict[str, str]] = {}
    description: ClassVar[dict[str, str]] = {}
    order: ClassVar[int] = 100
    needs_root: ClassVar[bool] = False
    dynamic: ClassVar[bool] = False

    @classmethod
    def relevant(cls, env: Any) -> bool:
        if "any" in cls.de or not getattr(env, "desktop", ""):
            return True
        return env.desktop in cls.de

    @classmethod
    def missing_tools(cls, env: Any) -> list[str]:
        return [tool for tool in cls.requires if not which(tool)]

    @classmethod
    def supported(cls) -> bool:
        return True

    @classmethod
    def available(cls, env: Any) -> bool:
        return cls.relevant(env) and not cls.missing_tools(env) and cls.supported()

    def __init__(self, ctx: TweakContext) -> None:
        self.ctx = ctx

    # --- публичный API твика --------------------------------------------------------
    def status(self) -> bool | str | None:
        return None

    def preview_commands(self, value: Any = True) -> list[str]:
        old = self.ctx.dry_run
        self.ctx.dry_run = True
        try:
            return [c.describe() for c in self._commands_for(value)]
        finally:
            self.ctx.dry_run = old

    def apply(self, value: Any = True) -> ApplyReport:
        return self.run_commands(self._commands_for(value))

    def revert(self, backup_value: Any = None) -> ApplyReport:
        if backup_value is not None:
            return self.apply(backup_value)
        return self.run_commands(self.commands_revert())

    # --- команды для подклассов -----------------------------------------------------
    def commands_apply(self) -> list[Any]:
        return []

    def commands_disable(self) -> list[Any]:
        return []

    def commands_set(self, name: str) -> list[Any]:
        return []

    def commands_revert(self) -> list[Any]:
        return []

    def _commands_for(self, value: Any) -> list[Any]:
        if self.kind == "choice":
            return self.commands_set(str(value))
        if self.kind == "action":
            return self.commands_apply()
        return self.commands_apply() if bool(value) else self.commands_disable()

    def run_commands(self, cmds: list[Any]) -> ApplyReport:
        report = ApplyReport()
        if self.ctx.dry_run:
            report.applied = [c.describe() for c in cmds]
            return report
        for cmd in cmds:
            ok, text = cmd.execute()
            if ok:
                report.applied.append(cmd.describe())
            else:
                report.ok = False
                report.errors.append(f"{cmd.describe()}: {text}")
        return report
