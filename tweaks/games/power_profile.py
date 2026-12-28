"""Питание: автовыбор powerprofilesctl / tuned-adm / tlp, учёт falcond (Nobara)."""
from __future__ import annotations

from core.facts import detect_power_backend, falcond_status
from core.runner import run
from tweaks.base import Cmd, Tweak

SNAP_KEY = "power.profile"
PROFILES = ["power-saver", "balanced", "performance"]


class PowerProfileTweak(Tweak):
    id = "games.power_profile"
    category = "power"
    de = ("any",)
    kind = "choice"
    options = PROFILES
    title = {"ru": "Профиль питания", "en": "Power profile"}
    description = {
        "ru": "Автовыбор powerprofilesctl → tuned-adm → tlp. При активном falcond профиль не перетирается автопилотом.",
        "en": "Auto-detects powerprofilesctl → tuned-adm → tlp. Autopilot skips it when falcond is active.",
    }
    order = 50

    @classmethod
    def available(cls, env) -> bool:
        return detect_power_backend() != "none"

    def __init__(self, ctx) -> None:
        super().__init__(ctx)
        self.backend = detect_power_backend()

    def status(self) -> str | None:
        if self.backend == "powerprofilesctl":
            return run(["powerprofilesctl", "get"]).stdout.strip() or None
        if self.backend == "tuned-adm":
            out = run(["tuned-adm", "active"]).stdout.lower()
            if "performance" in out:
                return "performance"
            if "powersave" in out or "power-saver" in out:
                return "power-saver"
            return "balanced"
        if self.backend == "tlp":
            return "balanced"
        return None

    def _cmd_for(self, profile: str) -> list[Cmd]:
        if self.backend == "powerprofilesctl":
            return [Cmd(["powerprofilesctl", "set", profile])]
        if self.backend == "tuned-adm":
            profile_map = {
                "performance": "throughput-performance",
                "balanced": "balanced",
                "power-saver": "powersave",
            }
            return [Cmd(["tuned-adm", "profile", profile_map.get(profile, "balanced")])]
        if self.backend == "tlp":
            profile_map = {"performance": ["pkexec", "tlp", "ac"], "power-saver": ["pkexec", "tlp", "bat"], "balanced": ["pkexec", "tlp", "start"]}
            return [Cmd(profile_map.get(profile, ["pkexec", "tlp", "start"]))]
        return []

    def commands_set(self, name: str) -> list[Cmd]:
        profile = name if name in PROFILES else "balanced"
        if not self.ctx.dry_run:
            self.ctx.remember(SNAP_KEY, self.status() or "balanced", self.backend)
        return self._cmd_for(profile)

    def commands_apply(self) -> list[Cmd]:
        return self.commands_set("performance")

    def commands_disable(self) -> list[Cmd]:
        return self.commands_set("balanced")

    def commands_revert(self) -> list[Cmd]:
        if self.ctx.dry_run or not self.ctx.store.has(SNAP_KEY):
            return []
        original = self.ctx.store.original(SNAP_KEY) or "balanced"
        return self._cmd_for(str(original))
