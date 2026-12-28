"""Локальный аудит, обезличенный отчёт и самолечение (crash recovery)."""
from __future__ import annotations

import platform
import re
import socket
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from . import __version__
from .paths import home
from .rules import Rule, RuleCatalog
from .snapshots import (
    SnapshotStore,
    clear_game_session_flag,
    get_automation_mode,
    pending_game_session,
)


def anonymize(text: str, demo: bool = True) -> str:
    """Прячет домашний путь, имя пользователя, хост и локальные PCI-ID."""
    if not text:
        return ""
    try:
        home_str = str(home())
    except Exception:  # noqa: BLE001
        home_str = ""
    if home_str:
        text = text.replace(home_str, "~")
    text = re.sub(r"/home/[A-Za-z0-9._-]+", "~", text)
    text = re.sub(r"/Users/[A-Za-z0-9._-]+", "~", text)
    text = re.sub(r"/root(?=/|\b)", "~", text)
    try:
        user = home().name
        if user and len(user) > 2:
            text = text.replace(user, "<user>")
        host = socket.gethostname()
        if host:
            text = text.replace(host, "<host>")
    except Exception:  # noqa: BLE001
        pass
    text = re.sub(r"\[[0-9a-fA-F]{4}:[0-9a-fA-F]{4}\]", "[<pci>]", text)
    return text


def build_report(env: Any, *, facts: Any = None, store: SnapshotStore | None = None, engine: Any = None) -> str:
    """Короткая обезличенная сводка для GitHub Issue (без /home/<user>)."""
    store = store or SnapshotStore()
    lines = [
        f"vecore: v{__version__}",
        f"os: {env.distro} ({platform.machine()})",
        f"python: {platform.python_version()}",
        f"desktop: {env.de_label}",
        f"xdg_current_desktop: {getattr(env, 'desktop', 'unknown')}",
        f"xdg_session_type: {env.session_type}",
    ]
    if facts is not None:
        hw = facts.hardware
        lines += [
            f"power_backend: {facts.power_backend}",
            f"power_profile: {facts.power_profile}",
            f"falcond: {facts.falcond_running or facts.falcond}",
            f"cpu: {hw.cpu}",
            f"gpu: {hw.gpu}",
            f"laptop: {hw.laptop}",
            f"battery: {hw.battery}",
            f"on_battery: {hw.on_battery}",
            f"extensions_active: {len(facts.extensions)}",
            f"kwin_scripts_active: {len(facts.kwin_scripts)}",
        ]
    if engine is not None:
        lines.append(f"tweaks: {len(engine.registry.all())} available")
        lines.append(f"rules: {RuleCatalog().count()}")
    lines.append("tools:")
    tools = getattr(env, "tools", {}) or {}
    for name in sorted(tools):
        lines.append(f"  {name}: {'yes' if tools[name] else 'no'}")
    last = store.history(limit=3)
    if last:
        lines.append("last_commands:")
        for item in last:
            detail = anonymize(str(item.get("detail", "")), demo=True)
            command = anonymize(str(item.get("command", "")), demo=True)
            lines.append(
                f"  {item.get('tweak', '?')} {item.get('action', '?')} ok={item.get('ok', '?')}"
                + (f" cmd={command}" if command else "")
                + (f" detail={detail}" if detail else "")
            )
    return anonymize("\n".join(lines), demo=True)


@dataclass
class Finding:
    rule: Rule
    ok: bool
    commands: list[str] = field(default_factory=list)
    revert_commands: list[str] = field(default_factory=list)


@dataclass
class Audit:
    facts: Any
    findings: list[Finding]
    mode: str = "ask"
    crash: dict[str, Any] | None = None


class Auditor:
    def __init__(self, env: Any, engine: Any, store: SnapshotStore | None = None) -> None:
        self.env = env
        self.engine = engine
        self.store = store or engine.store
        self.catalog = RuleCatalog()

    def _rule_matches(self, rule: Rule, facts: Any) -> bool:
        cond = rule.condition or {}
        if "desktop" in cond and cond["desktop"] not in ("any", facts.desktop):
            return False
        if "session" in cond and cond["session"] != facts.session_type:
            return False
        if "tool" in cond and not facts.tools.get(str(cond["tool"]), False):
            return False
        if "no_falcond" in cond and cond["no_falcond"] and (facts.falcond or facts.falcond_running):
            return False
        if "battery" in cond and bool(cond["battery"]) != facts.hardware.battery:
            return False
        if "on_battery" in cond and bool(cond["on_battery"]) != facts.hardware.on_battery:
            return False
        if "tweak" in cond:
            tid = str(cond["tweak"])
            if self.engine.registry.get(tid) is None:
                return False
            status = self.engine.status(tid)
            if "equals" in cond:
                expected = cond["equals"]
                if isinstance(expected, bool):
                    if bool(status) != expected:
                        return False
                elif str(status) != str(expected):
                    return False
        return True

    def _commands_for(self, spec: dict[str, Any]) -> list[str]:
        tid = str(spec.get("tweak", ""))
        val = spec.get("value", True)
        return list(self.engine.preview_set(tid, val).commands)

    def scan(self, facts: Any | None = None) -> Audit:
        facts = facts or self.engine.scan_facts()
        findings: list[Finding] = []
        for rule in self.catalog.for_env(self.env):
            try:
                active = self._rule_matches(rule, facts)
            except Exception:  # noqa: BLE001
                active = False
            findings.append(
                Finding(
                    rule=rule,
                    ok=active,
                    commands=self._commands_for(rule.apply) if active else [],
                    revert_commands=self._commands_for(rule.revert) if active else [],
                )
            )
        return Audit(facts=facts, findings=findings, mode=get_automation_mode(), crash=pending_game_session())

    def recommendations(self, audit: Audit) -> list[Finding]:
        return [f for f in audit.findings if f.ok]

    def apply_rule(self, rule: Rule) -> Any:
        tid = str(rule.apply.get("tweak", rule.tweak))
        val = rule.apply.get("value", True)
        return self.engine.set_tweak(tid, val)

    def apply_recommended(self, audit: Audit) -> list[Any]:
        return [self.apply_rule(f.rule) for f in self.recommendations(audit)]

    def recover(self) -> list[Any]:
        results = self.engine.revert_all()
        if not self.engine.dry_run:
            clear_game_session_flag()
        return results
