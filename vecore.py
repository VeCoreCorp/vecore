#!/usr/bin/env python3
"""VECORE — твикер режимов рабочего стола (GNOME / KDE Plasma, Wayland).

Использование:
    vecore                      открыть GUI
    vecore --demo               GUI в демо-режиме (без имён и /home-путей)
    vecore preset games         применить пресет
    vecore revert --all         вернуть всё как было
    vecore audit                локальный аудит и рекомендации
    vecore report               обезличенный отчёт для баг-репорта
"""
from __future__ import annotations

import argparse
import json
import os
import signal
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from core import __version__  # noqa: E402
from core import autopilot as ap  # noqa: E402
from core import installer as inst  # noqa: E402
from core.auditor import Auditor, anonymize, build_report  # noqa: E402
from core.engine import Engine  # noqa: E402
from core.env import detect  # noqa: E402
from core.i18n import detect_lang  # noqa: E402
from core.snapshots import (  # noqa: E402
    SnapshotStore,
    clear_game_session_flag,
    get_automation_mode,
    set_automation_mode,
)

CLI_TEXT = {
    "usage_unknown_preset": {"ru": "Пресет не найден: {name}. Доступны: {ids}", "en": "Preset not found: {name}. Available: {ids}"},
    "reverted": {"ru": "Исходные значения восстановлены", "en": "Original values restored"},
    "nothing": {"ru": "Нечего откатывать", "en": "Nothing to revert"},
    "no_recs": {"ru": "Рекомендаций нет", "en": "No recommendations"},
    "not_found": {"ru": "Не найдено: {name}", "en": "Not found: {name}"},
    "audit_title": {"ru": "Аудит системы VECORE", "en": "VECORE system audit"},
    "recs": {"ru": "Рекомендации ({n})", "en": "Recommendations ({n})"},
    "observed": {"ru": "Замечено", "en": "Observed"},
    "gain": {"ru": "Что улучшит", "en": "What it improves"},
    "mode": {"ru": "Режим автоматизации", "en": "Automation mode"},
    "advise_only": {"ru": "Режим advise: только советы, применение отключено", "en": "advise mode: recommendations only, apply is disabled"},
    "dry_run": {"ru": "dry-run: только показ команд", "en": "dry-run: commands only"},
    "theme_list": {"ru": "Каталог тем", "en": "Theme catalog"},
    "ext_list": {"ru": "Установленные расширения", "en": "Installed extensions"},
    "ext_catalog": {"ru": "Каталог расширений", "en": "Extension catalog"},
    "pack_list": {"ru": "Райс-паки (*.vecore.json)", "en": "Rice packs (*.vecore.json)"},
    "autopilot": {"ru": "Автопилот VECORE", "en": "VECORE autopilot"},
    "report_written": {"ru": "Отчёт записан", "en": "Report written"},
    "recover_pending": {"ru": "Найдена незавершённая игровая сессия ({preset})", "en": "Unfinished game session found ({preset})"},
    "no_session": {"ru": "Незавершённых сессий нет", "en": "No unfinished sessions"},
}


def T(key: str, lang: str, **kw) -> str:
    tpl = CLI_TEXT.get(key, {}).get(lang) or CLI_TEXT.get(key, {}).get("en") or key
    return tpl.format(**kw) if kw else tpl


def _parent() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(add_help=False)
    p.add_argument("--demo", action="store_true", default=argparse.SUPPRESS, help="demo: hide username, /home paths, local IDs")
    p.add_argument("--dry-run", action="store_true", default=argparse.SUPPRESS, help="show commands without applying")
    p.add_argument("--allow-root", action="store_true", default=argparse.SUPPRESS, help="allow pkexec tweaks")
    p.add_argument("--lang", choices=("ru", "en"), default=argparse.SUPPRESS, help="output language (EN by default)")
    p.add_argument("--gui", action="store_true", default=argparse.SUPPRESS, help="open the GUI")
    return p


def build_parser() -> argparse.ArgumentParser:
    common = _parent()
    parser = argparse.ArgumentParser(
        prog="vecore",
        description="VECORE — dark-green desktop mode tweaker (GNOME / KDE Plasma, Wayland)",
        parents=[common],
    )
    parser.add_argument("--version", action="version", version=f"VECORE {__version__}")
    sub = parser.add_subparsers(dest="cmd")

    sub.add_parser("gui", parents=[common], help="open the GUI")
    sub.add_parser("status", parents=[common], help="short status")
    p_list = sub.add_parser("list", parents=[common], help="list tweaks")
    p_list.add_argument("category", nargs="?", default="")

    p_preset = sub.add_parser("preset", parents=[common], help="apply preset (normal, games)")
    p_preset.add_argument("name")

    p_rev = sub.add_parser("revert", parents=[common], help="revert one tweak or --all")
    p_rev.add_argument("tweak", nargs="?")
    p_rev.add_argument("--all", action="store_true")

    p_audit = sub.add_parser("audit", parents=[common], help="local audit and recommendations")
    p_audit.add_argument("--mode", choices=("advise", "ask", "auto"))
    p_audit.add_argument("--apply-recommended", action="store_true")
    p_audit.add_argument("--recover", action="store_true")

    p_rep = sub.add_parser("report", parents=[common], help="anonymized report for GitHub issues")
    p_rep.add_argument("file", nargs="?")
    sub.add_parser("diagnose", parents=[common], help="alias for report")

    p_theme = sub.add_parser("theme", parents=[common], help="theme library")
    tsub = p_theme.add_subparsers(dest="theme_cmd")
    tsub.add_parser("list", parents=[common])
    for name, has_id in (("install", True), ("apply", True), ("remove", True), ("revert", False)):
        tp = tsub.add_parser(name, parents=[common])
        if has_id:
            tp.add_argument("id")

    p_ext = sub.add_parser("ext", parents=[common], help="extensions manager")
    esub = p_ext.add_subparsers(dest="ext_cmd")
    esub.add_parser("list", parents=[common])
    esub.add_parser("catalog", parents=[common])
    ei = esub.add_parser("install", parents=[common]); ei.add_argument("id")
    er = esub.add_parser("remove", parents=[common]); er.add_argument("uuid")
    ez = esub.add_parser("install-zip", parents=[common]); ez.add_argument("path")
    ef = esub.add_parser("flag", parents=[common]); ef.add_argument("uuid")
    et = esub.add_parser("toggle", parents=[common]); et.add_argument("uuid"); et.add_argument("state", choices=("on", "off"))

    p_pack = sub.add_parser("pack", parents=[common], help="rice packs (*.vecore.json)")
    psub = p_pack.add_subparsers(dest="pack_cmd")
    psub.add_parser("list", parents=[common])
    pa = psub.add_parser("apply", parents=[common]); pa.add_argument("id")
    pi = psub.add_parser("import", parents=[common]); pi.add_argument("path")
    pe = psub.add_parser("export", parents=[common]); pe.add_argument("id"); pe.add_argument("file")
    pd = psub.add_parser("delete", parents=[common]); pd.add_argument("id")

    p_auto = sub.add_parser("autopilot", parents=[common], help="background games/battery autopilot")
    p_auto.add_argument("--once", action="store_true")

    return parser


class Ctx:
    def __init__(self, args: argparse.Namespace) -> None:
        self.lang = getattr(args, "lang", None) or detect_lang()
        self.demo = bool(getattr(args, "demo", False))
        self.dry_run = bool(getattr(args, "dry_run", False))
        self.allow_root = bool(getattr(args, "allow_root", False))
        self.env = detect()
        self.store = SnapshotStore()
        self.engine = Engine(self.env, store=self.store, dry_run=self.dry_run, allow_root=self.allow_root)

    def mask(self, text: object) -> str:
        value = str(text or "")
        return anonymize(value, demo=True) if self.demo else value

    def say(self, text: object = "") -> None:
        print(self.mask(text))


def _print_results(ctx: Ctx, results: list) -> bool:
    ok_all = True
    for r in results:
        mark = "OK " if r.ok else "ERR"
        cmds = "; ".join(r.commands) if r.commands else ""
        err = "; ".join(r.errors) if r.errors else ""
        ctx.say(f"[{mark}] {r.tweak_id}  {cmds} {err}".rstrip())
        ok_all = ok_all and r.ok
    return ok_all


def _current_preset(engine: Engine) -> str:
    tweaks = [t for t in engine.registry.all() if t.kind != "action" and not t.id.startswith("gnome.extension:")]
    for preset in engine.presets.list():
        if not preset.builtin:
            continue
        comparable = [tid for tid in preset.tweaks if engine.registry.get(tid) is not None]
        if not comparable:
            continue
        ok = True
        for tid in comparable:
            val = preset.tweaks[tid]
            st = engine.status(tid)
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


def _cmd_status(ctx: Ctx) -> int:
    facts = ctx.engine.scan_facts()
    preset = _current_preset(ctx.engine)
    ctx.say(f"VECORE {__version__}")
    ctx.say(f"desktop: {ctx.env.de_label}  session: {ctx.env.session_type}  distro: {ctx.env.distro}")
    ctx.say(f"preset: {preset}")
    ctx.say(f"power: {facts.power_backend} / {facts.power_profile}")
    ctx.say(f"falcond: {'yes' if (facts.falcond or facts.falcond_running) else 'no'}")
    return 0


def _cmd_list(ctx: Ctx, category: str) -> int:
    for tw in ctx.engine.registry.all():
        if tw.id.startswith("gnome.extension:"):
            continue
        if category and tw.category != category:
            continue
        val = "action" if tw.kind == "action" else ctx.engine.status(tw.id)
        root = " [ROOT]" if getattr(tw, "needs_root", False) else ""
        ctx.say(f"{tw.id:<34} {tw.category:<10} {tw.de[0]:<6} {val}{root}")
    return 0


def _cmd_audit(ctx: Ctx, args: argparse.Namespace) -> int:
    auditor = Auditor(ctx.env, ctx.engine, ctx.store)
    if args.mode:
        set_automation_mode(args.mode)
    if args.recover:
        pending = auditor.engine.store  # keep reference; actual check below
        from core.snapshots import pending_game_session

        p = pending_game_session()
        if not p:
            ctx.say(T("no_session", ctx.lang))
            return 0
        ctx.say(T("recover_pending", ctx.lang, preset=p.get("preset", "?")))
        results = auditor.recover()
        _print_results(ctx, results)
        return 0
    aud = auditor.scan()
    recs = auditor.recommendations(aud)
    if args.apply_recommended:
        if aud.mode == "advise":
            ctx.say(T("advise_only", ctx.lang))
            return 0
        if ctx.dry_run:
            for fd in recs:
                ctx.say(f"[dry-run] {fd.rule.localized(ctx.lang, 'title')}")
                for c in fd.commands or ["(no changes)"]:
                    ctx.say("   " + c)
            return 0
        results = auditor.apply_recommended(aud)
        _print_results(ctx, results)
        aud = auditor.scan()
        recs = auditor.recommendations(aud)
    f = aud.facts
    ctx.say(f"== {T('audit_title', ctx.lang)} ==")
    ctx.say(f"DE: {f.desktop}  session: {f.session_type}  distro: {f.distro}")
    ctx.say(f"CPU: {f.hardware.cpu}")
    ctx.say(f"GPU: {f.hardware.gpu}")
    ctx.say(f"power: {f.power_backend} / {f.power_profile}  falcond: {'yes' if (f.falcond or f.falcond_running) else 'no'}")
    ctx.say(f"battery: {'yes' if f.hardware.battery else 'no'}  on_battery: {'yes' if f.hardware.on_battery else 'no'}")
    ctx.say(f"extensions: {len(f.extensions)} GNOME / {len(f.kwin_scripts)} KWin")
    ctx.say(f"{T('mode', ctx.lang)}: {aud.mode}")
    if aud.crash:
        ctx.say(f"! {T('recover_pending', ctx.lang, preset=aud.crash.get('preset', '?'))} → vecore revert --all")
    ctx.say(f"\n== {T('recs', ctx.lang, n=len(recs))} ==")
    for fd in recs:
        r = fd.rule
        ctx.say(f"\n[{r.severity}] {r.localized(ctx.lang, 'title')}")
        ctx.say(f"  {T('observed', ctx.lang)}: {r.localized(ctx.lang, 'observed')}")
        ctx.say(f"  {T('gain', ctx.lang)}: {r.localized(ctx.lang, 'gain')}")
        for c in fd.commands or ["(no changes)"]:
            ctx.say(f"  $ {c}")
    if not recs:
        ctx.say(f"  {T('no_recs', ctx.lang)}")
    return 0


def _cmd_preset(ctx: Ctx, name: str) -> int:
    preset = ctx.engine.presets.get(name)
    if preset is None:
        ids = ", ".join(p.id for p in ctx.engine.presets.list())
        ctx.say(T("usage_unknown_preset", ctx.lang, name=name, ids=ids))
        return 1
    if ctx.dry_run:
        ctx.say(f"# {T('dry_run', ctx.lang)}: preset {preset.id}")
        results = ctx.engine.apply_preset(preset)
        for r in results:
            ctx.say(f"[{'ok' if r.ok else 'skip'}] {r.tweak_id}")
            for c in r.commands or ["(no changes)"]:
                ctx.say("       " + c)
            for e in r.errors:
                ctx.say("       ! " + e)
        return 0
    results = ctx.engine.apply_preset(preset)
    return 0 if _print_results(ctx, results) else 1


def _cmd_revert(ctx: Ctx, args: argparse.Namespace) -> int:
    if args.all or not args.tweak:
        res = ctx.engine.revert_all()
        if ctx.dry_run:
            for r in res:
                ctx.say("[dry-run] " + "; ".join(r.commands))
            return 0
        _print_results(ctx, res)
        clear_game_session_flag()
        ctx.say(T("reverted", ctx.lang) if res else T("nothing", ctx.lang))
        return 0
    res = ctx.engine.revert_one(args.tweak)
    return 0 if _print_results(ctx, [res]) else 1


def _cmd_report(ctx: Ctx, path: str | None) -> int:
    text = build_report(ctx.env, facts=ctx.engine.scan_facts(), engine=ctx.engine, store=ctx.store)
    if path:
        p = Path(path)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")
        ctx.say(f"{T('report_written', ctx.lang)} → {ctx.mask(p)}")
    else:
        print(text)
    return 0


def _cmd_theme(ctx: Ctx, args: argparse.Namespace) -> int:
    action = args.theme_cmd or "list"
    entries = inst.load_theme_catalog()
    if action == "list":
        ctx.say(f"== {T('theme_list', ctx.lang)} ==")
        for e in entries:
            mark = "installed" if inst.theme_is_installed(e) else "available"
            ctx.say(f"{e.id:<22} {e.type:<13} [{mark}] {e.localized_name(ctx.lang)}")
        return 0
    if action == "revert":
        done = inst.themes_revert(ctx.store, dry_run=ctx.dry_run)
        for line in done:
            ctx.say(("dry-run: " if ctx.dry_run else "") + line)
        if not done:
            ctx.say(T("nothing", ctx.lang))
        return 0
    entry = next((e for e in entries if e.id == args.id), None)
    if entry is None:
        ctx.say(T("not_found", ctx.lang, name=getattr(args, "id", "?")))
        return 1
    try:
        if action == "install":
            res = inst.theme_install(entry, dry_run=ctx.dry_run)
            ctx.say(json.dumps(res, ensure_ascii=False))
            return 0 if res.get("ok") else 1
        if action == "apply":
            if not ctx.dry_run and not inst.theme_is_installed(entry):
                inst.theme_install(entry)
            res = inst.theme_apply(entry, ctx.env, ctx.store, dry_run=ctx.dry_run)
            ctx.say(json.dumps(res, ensure_ascii=False))
            return 0 if res.get("ok") else 1
        if action == "remove":
            res = inst.theme_remove(entry)
            ctx.say(json.dumps(res, ensure_ascii=False))
            return 0 if res.get("ok") else 1
    except Exception as exc:  # noqa: BLE001
        ctx.say(f"ERR: {exc}")
        return 1
    return 0


def _cmd_ext(ctx: Ctx, args: argparse.Namespace) -> int:
    action = args.ext_cmd or "list"
    if action == "list":
        ctx.say(f"== {T('ext_list', ctx.lang)} ==")
        for r in inst.installed_extensions():
            tags = []
            if r["enabled"]:
                tags.append("enabled")
            tags.append(r["location"])
            if r["disableInGame"]:
                tags.append("disable_in_game")
            if r["bad"]:
                tags.append("BAD")
            ctx.say(f"{r['uuid']:<50} {' '.join(tags)}")
        return 0
    if action == "catalog":
        ctx.say(f"== {T('ext_catalog', ctx.lang)} ==")
        for e in inst.load_extension_catalog():
            compat = "ok" if inst.version_compatible(e) else "incompatible"
            installed = "installed" if (e.id in inst.installed_uuids()) else "not-installed"
            ctx.say(f"{e.id:<42} {e.type:<5} group={e.group:<9} [{compat}, {installed}] {e.localized('name', ctx.lang)}")
        return 0
    if action == "install":
        entry = next((e for e in inst.load_extension_catalog() if e.id == args.id), None)
        if entry is None:
            ctx.say(T("not_found", ctx.lang, name=args.id))
            return 1
        res = inst.extension_install(entry, dry_run=ctx.dry_run)
        ctx.say(json.dumps(res, ensure_ascii=False))
        return 0 if res.get("ok") else 1
    if action == "remove":
        res = inst.extension_remove(args.uuid, "gnome", dry_run=ctx.dry_run)
        ctx.say(json.dumps(res, ensure_ascii=False))
        return 0 if res.get("ok") else 1
    if action == "install-zip":
        res = inst.install_extension_zip(Path(args.path), dry_run=ctx.dry_run)
        ctx.say(json.dumps(res, ensure_ascii=False))
        return 0 if res.get("ok") else 1
    if action == "flag":
        if ctx.dry_run:
            cur = set(inst.load_disable_in_game())
            ctx.say(f"dry-run: disable_in_game[{args.uuid}] -> {args.uuid not in cur}")
            return 0
        flags = inst.toggle_disable_in_game(args.uuid)
        ctx.say(f"disable_in_game: {flags}")
        return 0
    if action == "toggle":
        want = args.state == "on"
        if ctx.dry_run:
            ctx.say(f"dry-run: gnome-extensions {'enable' if want else 'disable'} {args.uuid} (staged with status check)")
            return 0
        res = inst.toggle_extension(args.uuid, want)
        ctx.say(json.dumps(res, ensure_ascii=False))
        return 0 if res.get("ok") else 1
    return 0


def _cmd_pack(ctx: Ctx, args: argparse.Namespace) -> int:
    action = args.pack_cmd or "list"
    packs = inst.load_packs()
    if action == "list":
        ctx.say(f"== {T('pack_list', ctx.lang)} ==")
        for p in packs:
            ctx.say(f"{p.id:<18} {'builtin' if p.builtin else 'user':<8} {p.name.get(ctx.lang) or p.name.get('en', p.id)}")
        return 0
    if action == "apply":
        pack = next((p for p in packs if p.id == args.id), None)
        if pack is None:
            ctx.say(T("not_found", ctx.lang, name=args.id))
            return 1
        if ctx.dry_run:
            for line in inst.pack_preview(pack, ctx.env):
                ctx.say("[dry-run] " + line)
            return 0
        results = inst.pack_apply(pack, ctx.engine)
        return 0 if _print_results(ctx, results) else 1
    if action == "import":
        try:
            pack = inst.pack_import(Path(args.path))
        except Exception as exc:  # noqa: BLE001
            ctx.say(f"ERR: {exc}")
            return 1
        ctx.say(f"imported pack: {pack.id}")
        return 0
    if action == "export":
        pack = next((p for p in packs if p.id == args.id), None)
        if pack is None:
            ctx.say(T("not_found", ctx.lang, name=args.id))
            return 1
        path = inst.pack_export(pack, Path(args.file))
        ctx.say(f"exported → {ctx.mask(path)}")
        return 0
    if action == "delete":
        ok = inst.pack_delete(args.id)
        ctx.say("deleted" if ok else T("not_found", ctx.lang, name=args.id))
        return 0 if ok else 1
    return 0


def run(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    cmd = getattr(args, "cmd", None)
    lang = getattr(args, "lang", None) or detect_lang()
    demo = bool(getattr(args, "demo", False))

    if cmd in (None, "gui"):
        from ui.app import main as gui_main

        return gui_main(lang=lang, demo=demo)

    ctx = Ctx(args)
    if cmd == "status":
        return _cmd_status(ctx)
    if cmd == "list":
        return _cmd_list(ctx, args.category)
    if cmd == "preset":
        return _cmd_preset(ctx, args.name)
    if cmd == "revert":
        return _cmd_revert(ctx, args)
    if cmd == "audit":
        return _cmd_audit(ctx, args)
    if cmd in ("report", "diagnose"):
        return _cmd_report(ctx, getattr(args, "file", None))
    if cmd == "theme":
        return _cmd_theme(ctx, args)
    if cmd == "ext":
        return _cmd_ext(ctx, args)
    if cmd == "pack":
        return _cmd_pack(ctx, args)
    if cmd == "autopilot":
        if ctx.dry_run:
            ctx.say(f"{T('autopilot', lang)}: watch={ap.DEFAULT_WATCH} hysteresis={ap.DEFAULT_HYSTERESIS}s")
            return 0
        return ap.run_daemon(ctx.env, dry_run=False, once=args.once)
    parser.print_help()
    return 0


def main() -> int:
    def _sigterm(_signum, _frame):
        raise KeyboardInterrupt

    signal.signal(signal.SIGTERM, _sigterm)
    try:
        return run()
    except KeyboardInterrupt:
        return 130


if __name__ == "__main__":
    sys.exit(main())
