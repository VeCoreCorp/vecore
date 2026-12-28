"""Мост QML ↔ ядро VECORE: твики, пресеты, темы, расширения, райс-паки, аудит."""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Any

from PySide6.QtCore import Property, QObject, Signal, Slot, QUrl

from core import __version__
from core import autopilot as autopilot_mod
from core import installer as inst
from core.auditor import Auditor, anonymize, build_report
from core.engine import Engine
from core.env import detect
from core.i18n import STRINGS, detect_lang, t
from core.paths import config_dir, themes_dir
from core.snapshots import (
    SnapshotStore,
    clear_game_session_flag,
    get_automation_mode,
    set_automation_mode,
)

REPO_ROOT = Path(__file__).resolve().parents[1]
CATEGORY_ICONS = {
    "general": "⚙",
    "visual": "◐",
    "extensions": "◫",
    "power": "⚡",
    "gaming": "◆",
    "audio": "♪",
}


def _url_to_path(url: str) -> str:
    text = str(url)
    if text.startswith("file://"):
        from urllib.parse import unquote

        return unquote(text[len("file://"):])
    return text


class Bridge(QObject):
    changed = Signal()
    toast = Signal(str)
    languageChanged = Signal()
    demoChanged = Signal()

    def __init__(self, lang: str | None = None, demo: bool = False) -> None:
        super().__init__()
        self._lang = lang if lang in ("ru", "en") else detect_lang()
        self._demo = bool(demo)
        self.env = detect()
        self.store = SnapshotStore()
        self.engine = Engine(self.env, store=self.store, dry_run=False)

    # --- строки и режим демо -----------------------------------------------------------
    def _t(self, key: str) -> str:
        return t(key, self._lang)

    def _m(self, text: Any) -> str:
        value = str(text or "")
        return anonymize(value, demo=True) if self._demo else value

    def _loc(self, item: dict[str, str]) -> str:
        if not isinstance(item, dict):
            return str(item)
        return item.get(self._lang) or item.get("en") or next(iter(item.values()), "")

    @Property("QVariantMap", notify=languageChanged)
    def strings(self) -> dict[str, str]:
        return {key: val.get(self._lang) or val.get("en") or key for key, val in STRINGS.items()}

    @Property(str, notify=languageChanged)
    def lang(self) -> str:  # type: ignore[override]
        return self._lang

    @Slot(str)
    def setLanguage(self, lang: str) -> None:
        if lang in ("ru", "en") and lang != self._lang:
            self._lang = lang
            self.languageChanged.emit()
            self.changed.emit()

    @Property(bool, notify=demoChanged)
    def demo(self) -> bool:
        return self._demo

    @Slot(bool)
    def setDemo(self, enabled: bool) -> None:
        val = bool(enabled)
        if val != self._demo:
            self._demo = val
            self.demoChanged.emit()
            self.changed.emit()

    @Property(str, constant=True)
    def appVersion(self) -> str:
        return __version__

    @Slot(str, result=str)
    def assetUrl(self, name: str) -> str:
        p = REPO_ROOT / "assets" / name
        return QUrl.fromLocalFile(str(p)).toString() if p.exists() else ""

    # --- статус -----------------------------------------------------------------------
    def _tw_dict(self, tw: Any) -> dict[str, Any]:
        status = self.engine.status(tw.id) if tw.kind != "action" else None
        return {
            "id": tw.id,
            "category": tw.category,
            "title": self._loc(getattr(tw, "title", {})) or tw.id,
            "description": self._loc(getattr(tw, "description", {})),
            "kind": tw.kind,
            "options": list(getattr(tw, "options", []) or []),
            "status": status,
            "icon": CATEGORY_ICONS.get(tw.category, "•"),
            "needsRoot": bool(getattr(tw, "needs_root", False)),
        }

    @Slot(result="QVariantList")
    def tweaks(self) -> list[dict[str, Any]]:
        return [self._tw_dict(tw) for tw in self.engine.registry.all() if not tw.id.startswith("gnome.extension:")]

    @Slot(result="QVariantMap")
    def statusSummary(self) -> dict[str, Any]:
        preset_id = self.currentPresetId()
        preset_labels = {
            "normal": self._t("preset.normal"),
            "games": self._t("preset.games"),
        }
        power = self.engine.status("games.power_profile") or "?"
        facts = self.engine.scan_facts()
        return {
            "presetId": preset_id,
            "presetLabel": preset_labels.get(preset_id, self._t("preset.custom") if preset_id == "custom" else preset_id.upper()),
            "power": str(power).upper(),
            "falcond": bool(facts.falcond or facts.falcond_running),
            "desktop": self.env.de_label,
            "session": self.env.session_type,
            "demo": self._demo,
            "lang": self._lang,
        }

    # --- пресеты ------------------------------------------------------------------------
    @Slot(result="QVariantList")
    def presets(self) -> list[dict[str, Any]]:
        active = self.currentPresetId()
        out = []
        for p in self.engine.presets.list():
            out.append(
                {
                    "id": p.id,
                    "name": self._loc(p.name),
                    "description": self._loc(p.description),
                    "builtin": p.builtin,
                    "active": p.id == active,
                    "tweaksCount": len(p.tweaks),
                    "themesCount": len(p.themes.get("install_apply") or []) if p.themes else 0,
                }
            )
        return out

    @Slot(result=str)
    def currentPresetId(self) -> str:
        tweaks = [t for t in self.engine.registry.all() if t.kind != "action" and not t.id.startswith("gnome.extension:")]
        if not tweaks:
            return "custom"
        for preset in self.engine.presets.list():
            if not preset.builtin:
                continue
            comparable = [tid for tid in preset.tweaks if self.engine.registry.get(tid) is not None]
            if not comparable:
                continue
            ok = True
            for tid in comparable:
                val = preset.tweaks[tid]
                st = self.engine.status(tid)
                if isinstance(val, bool):
                    if bool(st) != val:
                        ok = False
                        break
                elif str(st) != str(val):
                    ok = False
                    break
            if ok:
                return preset.id
        return "custom"

    @Slot(str)
    def applyPreset(self, preset_id: str) -> None:
        preset = self.engine.presets.get(preset_id)
        if preset is None:
            return
        self.engine.apply_preset(preset)
        self.changed.emit()
        self.toast.emit(self._t("toast.done"))

    @Slot(str, result="QVariantList")
    def presetPreview(self, preset_id: str) -> list[dict[str, Any]]:
        preset = self.engine.presets.get(preset_id)
        if preset is None:
            return []
        out = []
        for tid, val in preset.tweaks.items():
            if self.engine.registry.get(tid) is None:
                out.append({"id": tid, "commands": []})
                continue
            pv = self.engine.preview_set(tid, val)
            out.append({"id": tid, "commands": [self._m(c) for c in pv.commands]})
        for tid in (preset.themes.get("install_apply") or []):
            entry = next((e for e in inst.load_theme_catalog() if e.id == tid), None)
            if entry:
                cmds = inst.preview_theme_install(entry) + inst.preview_theme_apply(entry, self.env)
                out.append({"id": f"theme:{tid}", "commands": [self._m(c) for c in cmds]})
        for uuid, en in (preset.extensions or {}).items():
            out.append({"id": f"ext:{uuid}", "commands": [f"gnome-extensions {'enable' if en else 'disable'} {uuid}"]})
        return out

    # --- твики -------------------------------------------------------------------------
    @Slot(str, result=str)
    def previewCommands(self, tweak_id: str) -> str:
        tw = self.engine.registry.get(tweak_id)
        if tw is None:
            return ""
        if tw.kind == "choice":
            opts = getattr(tw, "options", []) or []
            cur = self.engine.status(tweak_id)
            nxt = opts[(opts.index(cur) + 1) % len(opts)] if cur in opts and len(opts) > 1 else (opts[0] if opts else "")
            value = nxt
        elif tw.kind == "action":
            value = True
        else:
            value = not bool(self.engine.status(tweak_id))
        pv = self.engine.preview_set(tweak_id, value)
        return self._m("\n".join(pv.commands) or "(no changes)")

    @Slot(str, result=str)
    def previewRevert(self, tweak_id: str) -> str:
        pv = self.engine.preview_revert(tweak_id)
        return self._m("\n".join(pv.commands) or "(no saved original value)")

    @Slot(str, "QVariant")
    def setTweak(self, tweak_id: str, value: Any) -> None:
        res = self.engine.set_tweak(tweak_id, value)
        self.changed.emit()
        if not res.ok and res.errors:
            self.toast.emit("ERR: " + self._m("; ".join(res.errors)))

    @Slot(str, "QVariant")
    def setTweakRoot(self, tweak_id: str, value: Any) -> None:
        engine = Engine(self.env, store=self.store, allow_root=True)
        res = engine.set_tweak(tweak_id, value)
        self.changed.emit()
        self.toast.emit(("OK " if res.ok else "ERR: ") + self._m("; ".join(res.errors)))

    @Slot(str)
    def revertTweak(self, tweak_id: str) -> None:
        self.engine.revert_one(tweak_id)
        self.changed.emit()

    @Slot()
    def revertAll(self) -> None:
        res = self.engine.revert_all()
        clear_game_session_flag()
        self.changed.emit()
        self.toast.emit(self._t("toast.reverted") if res else self._t("toast.nothing"))

    # --- аудит и автопилот ---------------------------------------------------------------
    @Slot(result="QVariantMap")
    def audit(self) -> dict[str, Any]:
        auditor = Auditor(self.env, self.engine, self.store)
        aud = auditor.scan()
        f = aud.facts
        facts = f.as_dict()
        for key in ("cpu", "gpu"):
            facts[key] = self._m(facts.get(key, ""))
        findings = []
        for fd in aud.findings:
            if not fd.ok:
                continue
            r = fd.rule
            findings.append(
                {
                    "id": r.id,
                    "severity": r.severity,
                    "title": self._loc(r.title),
                    "observed": self._loc(r.observed),
                    "gain": self._loc(r.gain),
                    "commandsText": self._m("\n".join(fd.commands) or "(no changes)"),
                    "tweak": str(r.apply.get("tweak", r.tweak)),
                }
            )
        history = []
        for item in self.store.history(limit=20):
            history.append(
                {
                    "tweak": item.get("tweak", ""),
                    "action": item.get("action", ""),
                    "ok": bool(item.get("ok")),
                    "command": self._m(item.get("command", "")),
                    "detail": self._m(item.get("detail", "")),
                }
            )
        return {
            "facts": facts,
            "mode": aud.mode,
            "crash": aud.crash or {},
            "findings": findings,
            "rulesTotal": len(aud.findings),
            "history": history,
            "report": build_report(self.env, facts=f, engine=self.engine, store=self.store),
        }

    @Slot(str)
    def setAutomation(self, mode: str) -> None:
        try:
            set_automation_mode(mode)
        except ValueError:
            return
        self.changed.emit()
        self.toast.emit(mode)

    @Slot(str)
    def applyRecommendation(self, rule_id: str) -> None:
        auditor = Auditor(self.env, self.engine, self.store)
        aud = auditor.scan()
        for fd in auditor.recommendations(aud):
            if fd.rule.id == rule_id:
                res = auditor.apply_rule(fd.rule)
                self.changed.emit()
                self.toast.emit(("OK " if res.ok else "ERR ") + rule_id)
                return

    @Slot()
    def applyRecommended(self) -> None:
        auditor = Auditor(self.env, self.engine, self.store)
        aud = auditor.scan()
        if aud.mode == "advise":
            self.toast.emit("advise")
            return
        results = auditor.apply_recommended(aud)
        self.changed.emit()
        self.toast.emit(("OK" if all(r.ok for r in results) else "ERR") + f" ({len(results)})")

    @Slot()
    def recoverCrash(self) -> None:
        auditor = Auditor(self.env, self.engine, self.store)
        auditor.recover()
        self.changed.emit()
        self.toast.emit(self._t("toast.reverted"))

    @Slot()
    def copyReport(self) -> None:
        from PySide6.QtGui import QGuiApplication

        app = QGuiApplication.instance()
        if app is not None:
            app.clipboard().setText(self.audit().get("report", ""))
            self.toast.emit(self._t("btn.copy_report"))

    def _autopilot_pid(self) -> int | None:
        try:
            return int((config_dir() / "autopilot.pid").read_text(encoding="utf-8").strip())
        except (OSError, ValueError):
            return None

    def _autopilot_running(self) -> bool:
        pid = self._autopilot_pid()
        if not pid:
            return False
        try:
            os.kill(pid, 0)
            return True
        except OSError:
            return False

    @Slot(result="QVariantMap")
    def autopilotInfo(self) -> dict[str, Any]:
        cfg = autopilot_mod.load_config()
        return {
            "hysteresis": float(cfg.get("hysteresis", autopilot_mod.DEFAULT_HYSTERESIS)),
            "batteryAuto": bool(cfg.get("battery_auto", True)),
            "running": self._autopilot_running(),
            "mode": get_automation_mode(),
        }

    @Slot("QVariant", bool)
    def autopilotSet(self, hysteresis: Any, battery_auto: bool) -> None:
        try:
            h = max(3.0, min(5.0, float(hysteresis)))
        except (TypeError, ValueError):
            h = autopilot_mod.DEFAULT_HYSTERESIS
        cfg = autopilot_mod.load_config()
        cfg["hysteresis"] = h
        cfg["battery_auto"] = bool(battery_auto)
        autopilot_mod.save_config(cfg)
        self.changed.emit()

    @Slot()
    def autopilotToggle(self) -> None:
        pfile = config_dir() / "autopilot.pid"
        if self._autopilot_running():
            pid = self._autopilot_pid()
            if pid:
                try:
                    os.kill(pid, 15)
                except OSError:
                    pass
            try:
                pfile.unlink()
            except OSError:
                pass
            self.changed.emit()
            return
        try:
            proc = subprocess.Popen(
                [sys.executable, str(REPO_ROOT / "vecore.py"), "autopilot"],
                cwd=str(REPO_ROOT),
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                start_new_session=True,
            )
            pfile.parent.mkdir(parents=True, exist_ok=True)
            pfile.write_text(str(proc.pid), encoding="utf-8")
        except OSError as exc:
            self.toast.emit("ERR: " + str(exc))
        self.changed.emit()

    # --- расширения ----------------------------------------------------------------------
    @Slot(result="QVariantList")
    def installedExtensions(self) -> list[dict[str, Any]]:
        rows = []
        for r in inst.installed_extensions():
            rows.append(
                {
                    "uuid": r["uuid"],
                    "name": self._m(r["name"]) if self._demo else r["name"],
                    "enabled": r["enabled"],
                    "location": r["location"],
                    "disableInGame": r["disableInGame"],
                    "bad": r["bad"],
                }
            )
        return rows

    @Slot(result="QVariantList")
    def extensionCatalog(self) -> list[dict[str, Any]]:
        groups = {g["id"]: g["name"] for g in inst.extension_groups()}
        out = []
        for e in inst.load_extension_catalog():
            g = groups.get(e.group, {})
            out.append(
                {
                    "id": e.id,
                    "name": e.localized("name", self._lang),
                    "description": e.localized("description", self._lang),
                    "type": e.type,
                    "groupName": (g.get(self._lang) or g.get("en") or e.group) if isinstance(g, dict) else str(g),
                    "compatible": inst.version_compatible(e),
                    "installed": inst.is_installed_extension(e) if hasattr(inst, "is_installed_extension") else (e.id in inst.installed_uuids()),
                    "preinstalled": e.preinstalled,
                    "shellVersions": "/".join(e.shell_version),
                }
            )
        return out

    @Slot(str, bool)
    def toggleExtension(self, uuid: str, enable: bool) -> None:
        res = inst.toggle_extension(uuid, enable)
        self.changed.emit()
        self.toast.emit(("OK " if res.get("ok") else "ERR: " + str(res.get("detail", ""))) + f" {uuid}")

    @Slot(str)
    def toggleExtensionRule(self, uuid: str) -> None:
        inst.toggle_disable_in_game(uuid)
        self.changed.emit()

    @Slot(str)
    def openExtensionPrefs(self, uuid: str) -> None:
        try:
            subprocess.Popen(["gnome-extensions", "prefs", uuid])
        except OSError:
            pass

    @Slot(str)
    def installExtension(self, ext_id: str) -> None:
        entry = next((e for e in inst.load_extension_catalog() if e.id == ext_id), None)
        if entry is None:
            return
        res = inst.extension_install(entry)
        self.changed.emit()
        self.toast.emit(("OK " if res.get("ok") else "ERR: " + str(res.get("error", ""))) + f" {ext_id}")

    @Slot(str)
    def removeExtension(self, ext_id: str) -> None:
        entry = next((e for e in inst.load_extension_catalog() if e.id == ext_id), None)
        ext_type = entry.type if entry else "gnome"
        res = inst.extension_remove(ext_id, ext_type)
        self.changed.emit()
        self.toast.emit(("OK " if res.get("ok") else "ERR: " + str(res.get("error", ""))) + f" {ext_id}")

    @Slot(str)
    def installExtensionZip(self, url: str) -> None:
        path = Path(_url_to_path(url))
        res = inst.install_extension_zip(path)
        self.changed.emit()
        self.toast.emit(("OK " if res.get("ok") else "ERR: " + str(res.get("error", ""))) + f" {path.name}")

    @Slot(str, result=str)
    def extensionPreview(self, ext_id: str) -> str:
        entry = next((e for e in inst.load_extension_catalog() if e.id == ext_id), None)
        if entry is None:
            return ""
        return self._m("\n".join(inst.preview_extension_install(entry)))

    # --- темы ---------------------------------------------------------------------------
    @Slot(result="QVariantList")
    def themeCatalog(self) -> list[dict[str, Any]]:
        out = []
        for e in inst.load_theme_catalog():
            steps = inst.preview_theme_install(e) + inst.preview_theme_apply(e, self.env)
            out.append(
                {
                    "id": e.id,
                    "name": e.localized_name(self._lang),
                    "type": e.type,
                    "license": e.license,
                    "author": e.author,
                    "notes": e.note(self._lang),
                    "installed": inst.theme_is_installed(e),
                    "preinstalled": bool(e.raw.get("preinstalled")),
                    "commandsText": self._m("\n".join(steps)),
                }
            )
        return out

    @Slot(result="QVariantList")
    def installedThemes(self) -> list[dict[str, Any]]:
        rows = []
        known_folders: set[str] = set()
        for e in inst.load_theme_catalog():
            if e.folder:
                known_folders.add(e.folder)
            if inst.theme_is_installed(e) and not e.raw.get("preinstalled"):
                rows.append(
                    {
                        "id": e.id,
                        "name": e.localized_name(self._lang),
                        "type": e.type,
                        "builtin": True,
                        "preinstalled": False,
                    }
                )
        base = themes_dir()
        if base.is_dir():
            for child in sorted(base.iterdir()):
                if not child.is_dir() or child.name in known_folders:
                    continue
                if (child / "gtk-4.0").is_dir() or (child / "gtk-3.0").is_dir():
                    rows.append(
                        {
                            "id": f"local:{child.name}",
                            "name": self._m(child.name) if self._demo else child.name,
                            "type": "gtk",
                            "builtin": False,
                            "preinstalled": False,
                        }
                    )
        return rows

    @Slot(str, bool)
    def installTheme(self, theme_id: str, apply_after: bool = True) -> None:
        entry = next((e for e in inst.load_theme_catalog() if e.id == theme_id), None)
        if entry is None:
            return
        try:
            res = inst.theme_install(entry)
            if apply_after and res.get("ok"):
                res = inst.theme_apply(entry, self.env, self.store)
        except Exception as exc:  # noqa: BLE001
            self.toast.emit("ERR: " + str(exc))
            return
        self.changed.emit()
        self.toast.emit(("OK " if res.get("ok") else "ERR ") + theme_id)

    @Slot(str)
    def applyTheme(self, theme_id: str) -> None:
        if theme_id.startswith("local:"):
            name = theme_id.split(":", 1)[1]
            from core.runner import run

            cur = run(["gsettings", "get", "org.gnome.desktop.interface", "gtk-theme"]).stdout.strip().strip("'")
            if self.env.desktop == "gnome" and cur:
                self.store.remember("gsettings:org.gnome.desktop.interface:gtk-theme", cur, backend="gsettings")
            res = run(["gsettings", "set", "org.gnome.desktop.interface", "gtk-theme", name])
            self.changed.emit()
            self.toast.emit(("OK " if res.ok else "ERR ") + name)
            return
        entry = next((e for e in inst.load_theme_catalog() if e.id == theme_id), None)
        if entry is None:
            return
        try:
            if not inst.theme_is_installed(entry):
                inst.theme_install(entry)
            res = inst.theme_apply(entry, self.env, self.store)
        except Exception as exc:  # noqa: BLE001
            self.toast.emit("ERR: " + str(exc))
            return
        self.changed.emit()
        self.toast.emit(("OK " if res.get("ok") else "ERR ") + theme_id)

    @Slot()
    def revertTheme(self) -> None:
        done = inst.themes_revert(self.store)
        self.changed.emit()
        self.toast.emit(self._t("toast.reverted") if done else self._t("toast.nothing"))

    @Slot(str)
    def removeTheme(self, theme_id: str) -> None:
        entry = next((e for e in inst.load_theme_catalog() if e.id == theme_id), None)
        if entry is None:
            return
        res = inst.theme_remove(entry)
        self.changed.emit()
        self.toast.emit(("OK " if res.get("ok") else "ERR ") + theme_id)

    # --- райс-паки ------------------------------------------------------------------------
    @Slot(result="QVariantList")
    def packList(self) -> list[dict[str, Any]]:
        out = []
        for p in inst.load_packs():
            out.append(
                {
                    "id": p.id,
                    "name": self._loc(p.name),
                    "description": self._loc(p.description),
                    "builtin": p.builtin,
                    "tweaksCount": len(p.tweaks),
                    "themesCount": len(p.themes.get("install_apply") or []) if p.themes else 0,
                    "commandsText": self._m("\n".join(inst.pack_preview(p, self.env))),
                }
            )
        return out

    @Slot(str)
    def packApply(self, pack_id: str) -> None:
        pack = next((p for p in inst.load_packs() if p.id == pack_id), None)
        if pack is None:
            return
        results = inst.pack_apply(pack, self.engine)
        self.changed.emit()
        self.toast.emit(("OK" if all(r.ok for r in results) else "ERR") + f" {pack_id}")

    @Slot(str)
    def packImport(self, url: str) -> None:
        path = Path(_url_to_path(url))
        try:
            pack = inst.pack_import(path)
        except Exception as exc:  # noqa: BLE001
            self.toast.emit("ERR: " + str(exc))
            return
        self.changed.emit()
        self.toast.emit("+ " + pack.id)

    @Slot(str)
    def packDelete(self, pack_id: str) -> None:
        inst.pack_delete(pack_id)
        self.changed.emit()

    # --- диагностика / сервис -------------------------------------------------------------
    @Slot(result=str)
    def reportText(self) -> str:
        return build_report(self.env, facts=self.engine.scan_facts(), engine=self.engine, store=self.store)

    @Slot()
    def notifyChanged(self) -> None:
        self.changed.emit()

    @Slot()
    def quitApp(self) -> None:
        from PySide6.QtCore import QTimer

        def _quit() -> None:
            from PySide6.QtGui import QGuiApplication

            app = QGuiApplication.instance()
            if app is not None:
                app.quit()

        QTimer.singleShot(50, _quit)
