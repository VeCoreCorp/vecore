"""Движок VECORE: применение твиков, пресетов, тем, расширений и полный откат."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from .presets import Preset, PresetManager
from .snapshots import (
    SnapshotStore,
    clear_game_session_flag,
    write_game_session_flag,
)
from tweaks.registry import Registry


@dataclass
class Preview:
    tweak_id: str
    ok: bool
    commands: list[str] = field(default_factory=list)
    note: str = ""


@dataclass
class StepResult:
    tweak_id: str
    ok: bool
    commands: list[str] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)


class Engine:
    def __init__(
        self,
        env: Any,
        store: SnapshotStore | None = None,
        dry_run: bool = False,
        allow_root: bool = False,
    ) -> None:
        self.env = env
        self.store = store or SnapshotStore()
        self.dry_run = dry_run
        self.allow_root = allow_root
        self.registry = Registry(env=env, store=self.store, dry_run=dry_run)
        self.presets = PresetManager()

    # --- чтение -----------------------------------------------------------------
    def scan_facts(self) -> Any:
        from .facts import scan

        return scan(self.env, available_tweaks=[t.id for t in self.registry.all()])

    def status(self, tweak_id: str) -> Any:
        tw = self.registry.get(tweak_id)
        if tw is None:
            return None
        try:
            return tw.status()
        except Exception:  # noqa: BLE001
            return None

    def preview_set(self, tweak_id: str, value: Any) -> Preview:
        tw = self.registry.fresh(tweak_id, dry_run=True)
        if tw is None:
            return Preview(tweak_id, False, note="unavailable")
        try:
            cmds = tw.preview_commands(value)
        except Exception as exc:  # noqa: BLE001
            return Preview(tweak_id, False, note=str(exc))
        return Preview(tweak_id, True, cmds)

    def preview_revert(self, tweak_id: str) -> Preview:
        tw = self.registry.fresh(tweak_id, dry_run=True)
        if tw is None:
            return Preview(tweak_id, False, note="unavailable")
        try:
            cmds = [c.describe() for c in tw.commands_revert()]
        except Exception:  # noqa: BLE001
            cmds = []
        return Preview(tweak_id, True, cmds)

    # --- запись -------------------------------------------------------------------
    def set_tweak(self, tweak_id: str, value: Any) -> StepResult:
        tw = self.registry.fresh(tweak_id, dry_run=self.dry_run)
        if tw is None:
            return StepResult(tweak_id, False, errors=["unavailable"])
        if getattr(tw, "needs_root", False) and not self.allow_root:
            return StepResult(tweak_id, False, errors=["needs root: use --allow-root / подтверждение pkexec"])
        try:
            if tw.kind == "action" and hasattr(tw, "restart") and not self.dry_run:
                ok, msg = tw.restart()
                self.store.log(tweak_id, "action", ok, msg, tw.preview_commands(value)[0] if tw.preview_commands(value) else "")
                return StepResult(tweak_id, ok, tw.preview_commands(value), [] if ok else [msg])
            report = tw.apply(value)
        except Exception as exc:  # noqa: BLE001
            self.store.log(tweak_id, f"set={value}", False, str(exc))
            return StepResult(tweak_id, False, errors=[str(exc)])
        commands = list(report.applied) or tw.preview_commands(value)
        self.store.log(tweak_id, f"set={value}", report.ok, "; ".join(report.errors), "; ".join(commands[:2]))
        return StepResult(tweak_id, report.ok, commands, report.errors)

    def revert_one(self, tweak_id: str) -> StepResult:
        tw = self.registry.fresh(tweak_id, dry_run=self.dry_run)
        if tw is None:
            return StepResult(tweak_id, False, errors=["unavailable"])
        if getattr(tw, "needs_root", False) and not self.allow_root:
            return StepResult(tweak_id, False, errors=["needs root: use --allow-root"])
        try:
            report = tw.revert()
        except Exception as exc:  # noqa: BLE001
            return StepResult(tweak_id, False, errors=[str(exc)])
        self.store.log(tweak_id, "revert", report.ok, "; ".join(report.errors))
        return StepResult(tweak_id, report.ok, report.applied, report.errors)

    def revert_all(self) -> list[StepResult]:
        """Возвращает исходные значения всем ключам из snapshots.json."""
        results: list[StepResult] = []
        for key in list(self.store.keys()):
            prefix = key.split(":", 1)[0]
            if key == "power.profile":
                if self.registry.get("games.power_profile") is not None:
                    results.append(self.revert_one("games.power_profile"))
                elif self.registry.get("power.profile") is not None:
                    results.append(self.revert_one("power.profile"))
                if not self.dry_run:
                    self.store.forget(key)
                continue
            if key.startswith("gsettings:"):
                parts = key.split(":")
                if len(parts) < 3:
                    continue
                schema, gkey = parts[1], ":".join(parts[2:])
                original = self.store.original(key)
                from tweaks.base import Cmd
                from tweaks.gnome.common import format_strv

                value = format_strv(original) if isinstance(original, list) else str(original)
                cmd = Cmd(["gsettings", "set", schema, gkey, value])
                if self.dry_run:
                    results.append(StepResult(f"restore:{key}", True, [cmd.describe()], []))
                    continue
                ok, text = cmd.execute()
                results.append(StepResult(f"restore:{key}", ok, [cmd.describe()], [] if ok else [text]))
                if ok:
                    self.store.forget(key)
            elif key.startswith("kde:"):
                parts = key.split(":", 3)
                if len(parts) < 4:
                    continue
                _, fname, group, kkey = parts
                from tweaks.base import Cmd

                cmd = Cmd(["kwriteconfig6", "--file", fname, "--group", group, "--key", kkey, str(self.store.original(key))])
                if self.dry_run:
                    results.append(StepResult(f"restore:{key}", True, [cmd.describe()], []))
                    continue
                ok, text = cmd.execute()
                results.append(StepResult(f"restore:{key}", ok, [cmd.describe()], [] if ok else [text]))
                if ok:
                    self.store.forget(key)
            elif key.startswith("system:"):
                if not self.allow_root:
                    results.append(StepResult(f"restore:{key}", False, [], ["needs root: use --allow-root"]))
                    continue
                from tweaks.base import Cmd

                original = self.store.original(key)
                cmd = Cmd(["pkexec", "sysctl", "-w", f"vm.swappiness={original}"])
                if self.dry_run:
                    results.append(StepResult(f"restore:{key}", True, [cmd.describe()], []))
                    continue
                ok, text = cmd.execute()
                results.append(StepResult(f"restore:{key}", ok, [cmd.describe()], [] if ok else [text]))
                if ok:
                    self.store.forget(key)
        # файловые твики (Proton Wayland пишет env.d-файл, его нет в snapshots значений)
        for file_tweak in ("games.proton_wayland",):
            if self.registry.get(file_tweak) is not None:
                tw = self.registry.fresh(file_tweak, dry_run=self.dry_run)
                if tw is None:
                    continue
                rep = tw.revert()
                results.append(StepResult(file_tweak, rep.ok, rep.applied, rep.errors))
        if not self.dry_run:
            self.store.log("all", "revert_all", all(r.ok for r in results))
        return results

    # --- пресеты --------------------------------------------------------------------
    def apply_preset(self, preset: Preset, skip: set[str] | None = None) -> list[StepResult]:
        results: list[StepResult] = []
        skip = skip or set()
        for tweak_id, value in preset.tweaks.items():
            if tweak_id in skip:
                results.append(StepResult(tweak_id, True, [], ["skipped by rule"]))
                continue
            if self.registry.get(tweak_id) is None:
                results.append(StepResult(tweak_id, True, [], ["skipped: unavailable on this desktop"]))
                continue
            results.append(self.set_tweak(tweak_id, value))

        if getattr(preset, "extensions", None):
            changes = {str(k): bool(v) for k, v in preset.extensions.items()}
            if self.dry_run:
                for uuid, enable in changes.items():
                    results.append(
                        StepResult(
                            f"gnome.extension:{uuid}",
                            True,
                            [f"gnome-extensions {'enable' if enable else 'disable'} {uuid}"],
                            [],
                        )
                    )
            elif self.env.desktop == "gnome":
                from .installer import apply_gnome_extensions_staged

                for st in apply_gnome_extensions_staged(changes):
                    results.append(
                        StepResult(
                            f"gnome.extension:{st['uuid']}",
                            bool(st.get("ok")),
                            [],
                            [] if st.get("ok") else [st.get("detail", "")],
                        )
                    )

        if getattr(preset, "themes", None):
            from . import installer as inst

            ids = preset.themes.get("install_apply") or []
            for tid in ids:
                entry = next((e for e in inst.load_theme_catalog() if e.id == tid), None)
                if entry is None:
                    results.append(StepResult(f"theme:{tid}", True, [], ["skipped: theme not found"]))
                    continue
                if self.dry_run:
                    steps = inst.preview_theme_install(entry) + inst.preview_theme_apply(entry, self.env)
                    results.append(StepResult(f"theme:{tid}", True, steps, []))
                else:
                    try:
                        inst.theme_install(entry)
                        res = inst.theme_apply(entry, self.env, self.store)
                        results.append(
                            StepResult(
                                f"theme:{tid}",
                                bool(res.get("ok")),
                                res.get("commands", []),
                                res.get("errors", []),
                            )
                        )
                    except Exception as exc:  # noqa: BLE001
                        results.append(StepResult(f"theme:{tid}", False, [], [str(exc)]))

        if not self.dry_run:
            self.store.log(f"preset:{preset.id}", "apply", all(r.ok for r in results))
            if getattr(preset, "session_flag", False):
                write_game_session_flag(preset.id, list(preset.tweaks), reason="preset")
            elif preset.id == "normal":
                clear_game_session_flag()
        return results

    def current_as_preset(self, preset_id: str, name: str) -> Preset:
        tweaks: dict[str, Any] = {}
        for tw in self.registry.all():
            if tw.kind == "action":
                continue
            val = self.status(tw.id)
            if val is not None:
                tweaks[tw.id] = val
        return Preset(
            id=preset_id,
            name={"ru": name, "en": name},
            description={"ru": "Сохранено из текущего состояния", "en": "Saved from current state"},
            tweaks=tweaks,
        )
