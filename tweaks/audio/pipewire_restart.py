"""Звук: быстрый перезапуск PipeWire / WirePlumber при отвале гарнитуры."""
from __future__ import annotations

from core.runner import run, which
from tweaks.base import Cmd, Tweak


class PipewireRestartTweak(Tweak):
    id = "audio.pipewire_restart"
    category = "audio"
    de = ("any",)
    requires = ("systemctl",)
    kind = "action"
    title = {"ru": "Перезапустить звук (PipeWire)", "en": "Restart sound (PipeWire)"}
    description = {
        "ru": "Перезапускает wireplumber, pipewire и pipewire-pulse без sudo.",
        "en": "Restarts wireplumber, pipewire and pipewire-pulse without sudo.",
    }
    order = 70

    @classmethod
    def available(cls, env) -> bool:
        return which("systemctl") and (which("pipewire") or which("wpctl") or which("wireplumber"))

    def status(self) -> bool | None:
        return None

    def commands_apply(self) -> list[Cmd]:
        return [Cmd(["systemctl", "--user", "restart", u], optional=True) for u in ("wireplumber.service", "pipewire.service", "pipewire-pulse.service")]

    def restart(self) -> tuple[bool, str]:
        msgs = []
        for unit in ("wireplumber.service", "pipewire.service", "pipewire-pulse.service"):
            res = run(["systemctl", "--user", "restart", unit])
            msgs.append(f"{unit}: {'ok' if res.ok else res.text}")
        return True, "; ".join(msgs)
