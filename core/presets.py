"""Пресеты VECORE: встроенные и пользовательские; поддержка тем и расширений."""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from .paths import config_dir

PRESET_FORMAT = "vecore.preset/v1"
REPO_PRESETS_DIR = Path(__file__).resolve().parents[1] / "presets"


@dataclass
class Preset:
    id: str
    name: dict[str, str]
    description: dict[str, str] = field(default_factory=dict)
    tweaks: dict[str, Any] = field(default_factory=dict)
    themes: dict[str, Any] = field(default_factory=dict)
    extensions: dict[str, Any] = field(default_factory=dict)
    builtin: bool = False
    source: Path | None = None
    session_flag: bool = False


BUILTIN: list[Preset] = [
    Preset(
        id="normal",
        name={"ru": "Обычный", "en": "Normal"},
        description={
            "ru": "Обои, эффекты и анимации включены, питание сбалансированное.",
            "en": "Wallpaper, effects and animations on, balanced power.",
        },
        tweaks={
            "gnome.animations": True,
            "gnome.animation_speed": "normal",
            "gnome.hanabi": True,
            "gnome.heavy_extensions": False,
            "games.dnd": False,
            "kde.animations": True,
            "kde.blur": True,
            "games.power_profile": "balanced",
            "games.proton_wayland": False,
        },
        builtin=True,
    ),
    Preset(
        id="games",
        name={"ru": "Игры", "en": "Games"},
        description={
            "ru": "Без живых обоев и эффектов, питание на максимум, уведомления скрыты.",
            "en": "No live wallpaper or effects, max power, notifications hidden.",
        },
        tweaks={
            "gnome.animations": False,
            "gnome.animation_speed": "fast",
            "gnome.hanabi": False,
            "gnome.heavy_extensions": True,
            "games.dnd": True,
            "kde.animations": False,
            "kde.blur": False,
            "games.power_profile": "performance",
            "games.proton_wayland": True,
        },
        builtin=True,
        session_flag=True,
    ),
]


def user_presets_dir() -> Path:
    return config_dir() / "presets"


def _i18n(val: Any, default: str) -> dict[str, str]:
    if isinstance(val, dict):
        return {str(k): str(v) for k, v in val.items()}
    if isinstance(val, str) and val:
        return {"ru": val, "en": val}
    return {"ru": default, "en": default}


def _slug(text: str) -> str:
    return "".join(c if c.isalnum() or c in "-_" else "-" for c in text.lower()).strip("-") or "preset"


class PresetManager:
    def __init__(self) -> None:
        self.dir = user_presets_dir()

    def _load_json(self, path: Path, builtin: bool) -> Preset | None:
        try:
            raw = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return None
        if not isinstance(raw, dict) or not raw.get("id"):
            return None
        return Preset(
            id=_slug(str(raw["id"])),
            name=_i18n(raw.get("name"), str(raw["id"])),
            description=_i18n(raw.get("description"), ""),
            tweaks=dict(raw.get("tweaks") or {}),
            themes=dict(raw.get("themes") or {}),
            extensions=dict(raw.get("extensions") or {}),
            builtin=builtin,
            source=path,
            session_flag=bool(raw.get("session_flag", False)),
        )

    def list(self) -> list[Preset]:
        presets: dict[str, Preset] = {p.id: p for p in BUILTIN}
        for folder, builtin in ((REPO_PRESETS_DIR, True), (self.dir, False)):
            if not folder.is_dir():
                continue
            for path in sorted(folder.glob("*.json")):
                p = self._load_json(path, builtin)
                if not p:
                    continue
                if builtin:
                    presets.setdefault(p.id, p)
                else:
                    presets[p.id] = p
        return list(presets.values())

    def get(self, preset_id: str) -> Preset | None:
        for p in self.list():
            if p.id == preset_id:
                return p
        return None

    def save(self, preset: Preset) -> Path:
        self.dir.mkdir(parents=True, exist_ok=True)
        path = self.dir / f"{_slug(preset.id)}.json"
        data: dict[str, Any] = {
            "format": PRESET_FORMAT,
            "id": _slug(preset.id),
            "name": preset.name,
            "description": preset.description,
            "tweaks": preset.tweaks,
        }
        if preset.themes:
            data["themes"] = preset.themes
        if preset.extensions:
            data["extensions"] = preset.extensions
        if preset.session_flag:
            data["session_flag"] = True
        path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        return path

    def delete(self, preset_id: str) -> bool:
        if not self.dir.is_dir():
            return False
        for path in self.dir.glob("*.json"):
            p = self._load_json(path, False)
            if p and p.id == preset_id:
                path.unlink()
                return True
        return False

    def export(self, preset_id: str, destination: Path) -> Path:
        p = self.get(preset_id)
        if p is None:
            raise KeyError(preset_id)
        data: dict[str, Any] = {
            "format": PRESET_FORMAT,
            "id": p.id,
            "name": p.name,
            "description": p.description,
            "tweaks": p.tweaks,
            "exported_by": "vecore",
        }
        if p.themes:
            data["themes"] = p.themes
        if p.extensions:
            data["extensions"] = p.extensions
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        return destination

    def import_file(self, source: Path) -> Preset:
        raw = json.loads(source.read_text(encoding="utf-8"))
        if not isinstance(raw, dict) or "tweaks" not in raw:
            raise ValueError("invalid preset file: missing 'tweaks'")
        pid = _slug(str(raw.get("id") or source.stem.replace(".vecore", "")))
        p = Preset(
            id=pid,
            name=_i18n(raw.get("name"), pid),
            description=_i18n(raw.get("description"), ""),
            tweaks=dict(raw.get("tweaks") or {}),
            themes=dict(raw.get("themes") or {}),
            extensions=dict(raw.get("extensions") or {}),
        )
        self.save(p)
        return p
