"""Определение окружения: DE, Wayland/X11, доступные утилиты, дистрибутив."""
from __future__ import annotations

import os
import platform
from dataclasses import dataclass, field

from .runner import which

DESKTOP_MAP = {
    "gnome": "gnome",
    "unity": "gnome",
    "budgie": "gnome",
    "cinnamon": "gnome",
    "pantheon": "gnome",
    "kde": "kde",
    "plasma": "kde",
    "hyprland": "hyprland",
}

KNOWN_TOOLS = (
    "gsettings",
    "gnome-extensions",
    "gnome-shell",
    "kwriteconfig6",
    "kreadconfig6",
    "kpackagetool6",
    "qdbus6",
    "qdbus",
    "powerprofilesctl",
    "tuned-adm",
    "tlp-stat",
    "tlp",
    "falcond",
    "wpctl",
    "systemctl",
    "journalctl",
    "pkexec",
    "notify-send",
    "lspci",
    "pgrep",
    "plasmashell",
)


@dataclass
class Environment:
    desktop: str = "unknown"
    session_type: str = "unknown"
    distro: str = "Linux"
    tools: dict[str, bool] = field(default_factory=dict)

    @property
    def is_wayland(self) -> bool:
        return self.session_type == "wayland"

    @property
    def de_label(self) -> str:
        return {"gnome": "GNOME", "kde": "KDE Plasma", "hyprland": "Hyprland"}.get(self.desktop, "Unknown")

    def has(self, tool: str) -> bool:
        return bool(self.tools.get(tool, False))


def detect() -> Environment:
    raw = (os.environ.get("XDG_CURRENT_DESKTOP") or "").lower()
    tokens = [t.strip() for t in raw.replace(";", ":").split(":") if t.strip()]
    desktop = "unknown"
    for token in tokens:
        if token in DESKTOP_MAP:
            desktop = DESKTOP_MAP[token]
            break
    if desktop == "unknown" and (os.environ.get("KDE_FULL_SESSION") or os.environ.get("KDE_SESSION_VERSION")):
        desktop = "kde"
    if desktop == "unknown" and os.environ.get("HYPRLAND_INSTANCE_SIGNATURE"):
        desktop = "hyprland"

    session = (os.environ.get("XDG_SESSION_TYPE") or "").lower() or "unknown"
    if session == "unknown" and os.environ.get("WAYLAND_DISPLAY"):
        session = "wayland"
    if session == "unknown" and os.environ.get("DISPLAY"):
        session = "x11"

    distro = "Linux"
    try:
        with open("/etc/os-release", encoding="utf-8") as fh:
            for line in fh:
                if line.startswith("PRETTY_NAME="):
                    distro = line.split("=", 1)[1].strip().strip('"')
                    break
    except OSError:
        pass

    return Environment(
        desktop=desktop,
        session_type=session,
        distro=distro,
        tools={tool: which(tool) for tool in KNOWN_TOOLS},
    )


def machine_summary() -> str:
    return f"{platform.system()} {platform.machine()}"
