"""Локальный сканер фактов: DE, сессия, питание, falcond, железо, расширения."""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from .env import Environment, detect
from .runner import run, which


@dataclass
class Hardware:
    cpu: str = "unknown"
    gpu: str = "unknown"
    battery: bool = False
    on_battery: bool = False
    laptop: bool = False
    ac_online: bool = True


@dataclass
class Facts:
    desktop: str = "unknown"
    session_type: str = "unknown"
    distro: str = "Linux"
    power_backend: str = "none"
    power_profile: str = "unknown"
    falcond: bool = False
    falcond_running: bool = False
    tools: dict[str, bool] = field(default_factory=dict)
    extensions: list[str] = field(default_factory=list)
    kwin_scripts: list[str] = field(default_factory=list)
    hardware: Hardware = field(default_factory=Hardware)
    tweaks_available: list[str] = field(default_factory=list)

    def as_dict(self) -> dict[str, Any]:
        return {
            "desktop": self.desktop,
            "session_type": self.session_type,
            "distro": self.distro,
            "power_backend": self.power_backend,
            "power_profile": self.power_profile,
            "falcond": self.falcond_running or self.falcond,
            "falcond_running": self.falcond_running,
            "extensions": list(self.extensions),
            "kwin_scripts": list(self.kwin_scripts),
            "cpu": self.hardware.cpu,
            "gpu": self.hardware.gpu,
            "battery": self.hardware.battery,
            "on_battery": self.hardware.on_battery,
            "laptop": self.hardware.laptop,
            "ac_online": self.hardware.ac_online,
            "tweaks_available": list(self.tweaks_available),
        }


def _read(path: str | Path) -> str:
    try:
        return Path(path).read_text(encoding="utf-8", errors="replace").strip()
    except OSError:
        return ""


def _cpu_name() -> str:
    for line in _read("/proc/cpuinfo").splitlines():
        low = line.lower()
        if low.startswith("model name") or low.startswith("hardware"):
            return line.split(":", 1)[1].strip()
    return "unknown"


def _gpu_name() -> str:
    res = run(["lspci", "-nn"], timeout=5)
    if res.ok:
        for line in res.stdout.splitlines():
            low = line.lower()
            if "vga" in low or "3d controller" in low or "display controller" in low:
                return line.split(": ", 1)[-1].strip()
    for card in Path("/sys/class/drm").glob("card[0-9]/device/vendor"):
        vendor = _read(card)
        device = _read(card.parent / "device")
        if vendor:
            return f"{vendor}:{device}".strip(":")
    return "unknown"


def _battery_state() -> tuple[bool, bool, bool, bool]:
    battery = Path("/sys/class/power_supply/BAT0").exists() or Path("/sys/class/power_supply/BAT1").exists()
    on_battery = False
    if battery:
        status = _read("/sys/class/power_supply/BAT0/status").lower()
        if status:
            on_battery = status in ("discharging",)
    ac_online = True
    for ac in (Path("/sys/class/power_supply/AC"), Path("/sys/class/power_supply/AC0")):
        if ac.exists():
            ac_online = _read(ac / "online") == "1"
            break
    chassis = _read("/sys/class/dmi/id/chassis_type")
    laptop = battery or chassis in ("8", "9", "10", "14")
    return battery, on_battery, laptop, ac_online


def detect_power_backend() -> str:
    if which("powerprofilesctl"):
        return "powerprofilesctl"
    if which("tuned-adm"):
        return "tuned-adm"
    if which("tlp-stat"):
        return "tlp"
    return "none"


def power_profile() -> str:
    backend = detect_power_backend()
    if backend == "powerprofilesctl":
        return run(["powerprofilesctl", "get"]).stdout.strip() or "unknown"
    if backend == "tuned-adm":
        out = run(["tuned-adm", "active"]).stdout.lower()
        if "performance" in out:
            return "performance"
        if "powersave" in out or "power-saver" in out:
            return "power-saver"
        return "balanced"
    if backend == "tlp":
        return "balanced"
    return "unknown"


def falcond_status() -> tuple[bool, bool]:
    installed = which("falcond")
    running = False
    if which("pgrep"):
        res = run(["pgrep", "-x", "falcond"], timeout=3)
        running = res.ok and bool(res.stdout.strip())
    return installed, running


def active_gnome_extensions() -> list[str]:
    from .snapshots import SnapshotStore  # noqa: F401  (не используется, но импорт безопасен)

    res = run(["gsettings", "get", "org.gnome.shell", "enabled-extensions"])
    if not res.ok:
        return []
    raw = res.stdout.strip()
    if raw.startswith("@as "):
        raw = raw[4:].strip()
    if raw.startswith("[") and raw.endswith("]"):
        raw = raw[1:-1]
    return [p.strip().strip("'\"") for p in raw.split(",") if p.strip().strip("'\"")]


def kwin_scripts() -> list[str]:
    res = run(["kreadconfig6", "--file", "kwinrc", "--group", "Plugins", "--key", "enabledScripts"], timeout=5)
    if not res.ok or not res.stdout.strip():
        return []
    return [s.strip() for s in res.stdout.strip().split(",") if s.strip()]


def scan(env: Environment | None = None, available_tweaks: list[str] | None = None) -> Facts:
    env = env or detect()
    battery, on_battery, laptop, ac_online = _battery_state()
    fal_installed, fal_running = falcond_status()
    tools = {
        "gsettings": which("gsettings"),
        "gnome-extensions": which("gnome-extensions"),
        "gnome-shell": which("gnome-shell"),
        "kwriteconfig6": which("kwriteconfig6"),
        "kreadconfig6": which("kreadconfig6"),
        "kpackagetool6": which("kpackagetool6"),
        "qdbus6": which("qdbus6"),
        "powerprofilesctl": which("powerprofilesctl"),
        "tuned-adm": which("tuned-adm"),
        "tlp-stat": which("tlp-stat"),
        "falcond": which("falcond"),
        "wpctl": which("wpctl"),
        "systemctl": which("systemctl"),
        "journalctl": which("journalctl"),
        "pkexec": which("pkexec"),
        "lspci": which("lspci"),
    }
    return Facts(
        desktop=env.desktop,
        session_type=env.session_type,
        distro=env.distro,
        power_backend=detect_power_backend(),
        power_profile=power_profile(),
        falcond=fal_installed,
        falcond_running=fal_running,
        tools=tools,
        extensions=active_gnome_extensions() if env.desktop == "gnome" else [],
        kwin_scripts=kwin_scripts() if env.desktop == "kde" else [],
        hardware=Hardware(
            cpu=_cpu_name(),
            gpu=_gpu_name(),
            battery=battery,
            on_battery=on_battery,
            laptop=laptop,
            ac_online=ac_online,
        ),
        tweaks_available=list(available_tweaks or []),
    )
