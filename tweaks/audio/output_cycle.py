"""Звук: переключение аудиовыхода по кругу через wpctl (PipeWire)."""
from __future__ import annotations

import re

from core.runner import run, which
from tweaks.base import Cmd, Tweak


def _sinks_and_default() -> tuple[list[tuple[int, str]], int | None]:
    res = run(["wpctl", "status"])
    if not res.ok:
        return [], None
    sinks: list[tuple[int, str]] = []
    in_sinks = False
    default: int | None = None
    for line in res.stdout.splitlines():
        if "Sinks:" in line:
            in_sinks = True
            continue
        if in_sinks and ("Sources:" in line or "Streams:" in line or "Video" in line):
            break
        if in_sinks:
            m = re.match(r"\s*[│| ]*(\*)?\s*(\d+)\.\s+(.*)", line)
            if m:
                mark, sid, name = m.groups()
                sinks.append((int(sid), name.strip()))
                if mark == "*":
                    default = int(sid)
    return sinks, default


class AudioOutputCycleTweak(Tweak):
    id = "audio.output_cycle"
    category = "audio"
    de = ("any",)
    kind = "action"
    title = {"ru": "Переключить аудиовыход", "en": "Switch audio output"}
    description = {
        "ru": "Перебирает выходы PipeWire (наушники → колонки → HDMI).",
        "en": "Cycles PipeWire outputs (headphones → speakers → HDMI).",
    }
    order = 72

    @classmethod
    def available(cls, env) -> bool:
        return which("wpctl")

    def status(self) -> bool | None:
        return None

    def _next_id(self) -> int | None:
        sinks, default = _sinks_and_default()
        if len(sinks) < 2:
            return None
        ids = [s[0] for s in sinks]
        return ids[(ids.index(default) + 1) % len(ids)] if default in ids else ids[0]

    def commands_apply(self) -> list[Cmd]:
        nxt = self._next_id()
        return [Cmd(["wpctl", "set-default", str(nxt)])] if nxt is not None else []

    def restart(self) -> tuple[bool, str]:
        sinks, _ = _sinks_and_default()
        if not sinks:
            return False, "no audio sinks"
        nxt = self._next_id()
        if nxt is None:
            return True, f"only one sink: {sinks[0][1]}"
        res = run(["wpctl", "set-default", str(nxt)])
        return res.ok, res.text or f"default → {nxt}"
