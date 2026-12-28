"""База знаний правил: JSON-файлы из rules/ и ~/.config/vecore/rules/.

Правило: условие проверки + команда применения + откат + объяснение RU/EN.
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from .paths import user_rules_dir

REPO_RULES_DIR = Path(__file__).resolve().parents[1] / "rules"
SEVERITIES = ("info", "warning", "critical")


@dataclass
class Rule:
    id: str
    category: str
    de: tuple[str, ...]
    tweak: str
    title: dict[str, str]
    observed: dict[str, str]
    gain: dict[str, str]
    condition: dict[str, Any]
    apply: dict[str, Any]
    revert: dict[str, Any]
    severity: str = "info"
    tags: list[str] = field(default_factory=list)
    source: str = ""
    builtin: bool = True

    def localized(self, lang: str, key: str) -> str:
        val = getattr(self, key, "")
        if isinstance(val, dict):
            return val.get(lang) or val.get("en") or next(iter(val.values()), self.id)
        return str(val or "")


def _i18n(val: Any, default: str) -> dict[str, str]:
    if isinstance(val, dict):
        return {str(k): str(v) for k, v in val.items()}
    if isinstance(val, str) and val:
        return {"ru": val, "en": val}
    return {"ru": default, "en": default}


def _load_dir(path: Path, builtin: bool) -> list[Rule]:
    out: list[Rule] = []
    if not path.is_dir():
        return out
    for file in sorted(path.glob("*.json")):
        try:
            raw = json.loads(file.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if not isinstance(raw, dict) or not raw.get("id") or not raw.get("tweak"):
            continue
        try:
            out.append(
                Rule(
                    id=str(raw["id"]),
                    category=str(raw.get("category") or "general"),
                    de=tuple(raw.get("de") or ("any",)),
                    tweak=str(raw["tweak"]),
                    title=_i18n(raw.get("title"), raw["id"]),
                    observed=_i18n(raw.get("observed"), ""),
                    gain=_i18n(raw.get("gain"), ""),
                    condition=dict(raw.get("condition") or {}),
                    apply=dict(raw.get("apply") or {"tweak": raw["tweak"], "value": True}),
                    revert=dict(raw.get("revert") or {"tweak": raw["tweak"], "value": False}),
                    severity=str(raw.get("severity") or "info"),
                    tags=list(raw.get("tags") or []),
                    source=str(file),
                    builtin=builtin,
                )
            )
        except (TypeError, ValueError):
            continue
    return out


class RuleCatalog:
    def __init__(self) -> None:
        self.rules: dict[str, Rule] = {}
        self.reload()

    def reload(self) -> None:
        merged: dict[str, Rule] = {}
        for r in _load_dir(REPO_RULES_DIR, True):
            merged[r.id] = r
        for r in _load_dir(user_rules_dir(), False):
            merged[r.id] = r
        self.rules = merged

    def list(self) -> list[Rule]:
        return sorted(
            self.rules.values(),
            key=lambda r: (SEVERITIES.index(r.severity) if r.severity in SEVERITIES else 99, r.id),
        )

    def for_env(self, env: Any) -> list[Rule]:
        return [r for r in self.list() if "any" in r.de or env.desktop in r.de]

    def count(self) -> int:
        return len(self.rules)
