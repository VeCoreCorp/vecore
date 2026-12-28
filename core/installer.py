"""Установщик VECORE: темы, расширения и «райс-паки» (*.vecore.json).

Всё строго в user-space (~/.local/share, ~/.config/vecore), без sudo.
Архивы проверяются на sha256 и защищены от path traversal (zip-slip).
"""
from __future__ import annotations

import hashlib
import io
import json
import re
import shutil
import tarfile
import time
import urllib.request
import zipfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .paths import (
    color_schemes_dir,
    config_dir,
    extensions_rules_path,
    extensions_user_dir,
    icons_dir,
    plasma_dir,
    themes_dir,
    user_packs_dir,
)
from .runner import run, which

REPO_ROOT = Path(__file__).resolve().parents[1]
CATALOG_DIR = REPO_ROOT / "catalog"
PACKS_DIR = REPO_ROOT / "packs"
BAD_FILE = "bad-extensions.json"
MAX_BYTES = 200 * 1024 * 1024

VECORE_PALETTE = {
    "bg": "#0E1110",
    "card": "#151A18",
    "border": "#232C28",
    "accent": "#22E58B",
    "muted": "#8B9A93",
}


class ArchiveError(Exception):
    pass


# ============================ безопасные архивы ============================
def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()


def fetch_bytes(url: str, timeout: int = 30) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": "vecore/0.1"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:  # noqa: S310
        data = resp.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise ArchiveError("archive too large")
    return data


def _safe_target(name: str, dest: Path) -> Path:
    target = (dest / name).resolve()
    base = dest.resolve()
    if target != base and base not in target.parents:
        raise ArchiveError(f"unsafe path in archive: {name}")
    return target


def extract_zip_bytes(data: bytes, dest: Path, *, strip_root: bool = False) -> list[Path]:
    dest.mkdir(parents=True, exist_ok=True)
    written: list[Path] = []
    with zipfile.ZipFile(io.BytesIO(data)) as zf:
        names = zf.namelist()
        prefix = ""
        if strip_root and names:
            tops = {n.split("/", 1)[0] for n in names if n}
            if len(tops) == 1:
                prefix = next(iter(tops)) + "/"
        for info in zf.infolist():
            if info.is_dir():
                continue
            rel = info.filename
            if prefix and rel.startswith(prefix):
                rel = rel[len(prefix):]
            if not rel or rel.endswith("/"):
                continue
            if rel.startswith("/") or ".." in Path(rel).parts:
                raise ArchiveError(f"unsafe path in archive: {info.filename}")
            target = _safe_target(rel, dest)
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(zf.read(info))
            written.append(target)
    return written


def extract_tar_bytes(data: bytes, dest: Path, *, strip_root: bool = False) -> list[Path]:
    dest.mkdir(parents=True, exist_ok=True)
    written: list[Path] = []
    with tarfile.open(fileobj=io.BytesIO(data), mode="r:*") as tf:
        members = tf.getmembers()
        prefix = ""
        if strip_root and members:
            tops = {m.name.split("/", 1)[0] for m in members if m.name}
            if len(tops) == 1:
                prefix = next(iter(tops)) + "/"
        for m in members:
            if not m.isfile():
                continue
            rel = m.name
            if prefix and rel.startswith(prefix):
                rel = rel[len(prefix):]
            if rel.startswith("/") or ".." in Path(rel).parts:
                raise ArchiveError(f"unsafe path in archive: {m.name}")
            target = _safe_target(rel, dest)
            target.parent.mkdir(parents=True, exist_ok=True)
            fh = tf.extractfile(m)
            if fh is None:
                continue
            target.write_bytes(fh.read())
            written.append(target)
    return written


def install_from_bytes(data: bytes, dest: Path, *, expected_sha256: str = "", strip_root: bool = False) -> dict[str, Any]:
    if expected_sha256 and sha256_bytes(data).lower() != expected_sha256.strip().lower():
        raise ArchiveError("sha256 mismatch")
    if data[:4] == b"PK\x03\x04":
        files = extract_zip_bytes(data, dest, strip_root=strip_root)
    elif data[:2] == b"\x1f\x8b" or data[257:262] == b"ustar":
        files = extract_tar_bytes(data, dest, strip_root=strip_root)
    else:
        raise ArchiveError("unknown archive format (zip/tar expected)")
    if not files:
        raise ArchiveError("archive is empty")
    return {"dest": str(dest), "files": len(files)}


# ================================ темы ====================================
@dataclass
class ThemeEntry:
    id: str
    name: str
    type: str
    de: tuple[str, ...]
    license: str
    author: str
    sha256: str
    target: str
    folder: str
    settings: dict[str, str]
    raw: dict[str, Any]

    def localized_name(self, lang: str = "en") -> str:
        n = self.raw.get("name")
        if isinstance(n, dict):
            return n.get(lang) or n.get("en") or self.id
        return str(n or self.id)

    def note(self, lang: str = "en") -> str:
        n = self.raw.get("notes")
        if isinstance(n, dict):
            return n.get(lang) or n.get("en") or ""
        return str(n or "")


def _target_for(kind: str) -> str:
    return {
        "gtk": "themes",
        "icon": "icons",
        "cursor": "icons",
        "color-scheme": "color-schemes",
        "plasma": "plasma",
    }.get(kind, "themes")


def load_theme_catalog() -> list[ThemeEntry]:
    path = CATALOG_DIR / "themes.json"
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    out: list[ThemeEntry] = []
    for item in raw.get("themes") or []:
        if not isinstance(item, dict) or not item.get("id"):
            continue
        out.append(
            ThemeEntry(
                id=str(item["id"]),
                name=str(item.get("name") or item["id"]),
                type=str(item.get("type") or "gtk"),
                de=tuple(item.get("de") or ("any",)),
                license=str(item.get("license") or ""),
                author=str(item.get("author") or ""),
                sha256=str(item.get("sha256") or ""),
                target=str(item.get("target") or _target_for(str(item.get("type") or "gtk"))),
                folder=str(item.get("folder") or item["id"]),
                settings={str(k): str(v) for k, v in (item.get("settings") or {}).items()},
                raw=item,
            )
        )
    return out


def theme_target_dir(entry: ThemeEntry) -> Path:
    return {
        "themes": themes_dir(),
        "icons": icons_dir(),
        "color-schemes": color_schemes_dir(),
        "plasma": plasma_dir(),
    }.get(entry.target, themes_dir())


def theme_is_installed(entry: ThemeEntry) -> bool:
    if entry.raw.get("preinstalled"):
        return True
    if not entry.folder:
        return False
    p = theme_target_dir(entry) / entry.folder
    if entry.target in ("themes", "icons", "plasma"):
        return p.is_dir() and any(p.iterdir())
    return p.exists()


def _palette_colors_text() -> str:
    return """[General]
ColorScheme=VecoreGreen
Name=VECORE Green
shadeSortColumn=true

[Colors:Window]
BackgroundNormal=14,17,16
ForegroundNormal=232,239,234
BackgroundAlternate=21,26,24
ForegroundInactive=139,154,147
DecorationFocus=34,229,139
DecorationHover=34,229,139

[Colors:View]
BackgroundNormal=21,26,24
ForegroundNormal=232,239,234
DecorationFocus=34,229,139

[Colors:Button]
BackgroundNormal=35,44,40
ForegroundNormal=232,239,234
DecorationFocus=34,229,139

[Colors:Selection]
BackgroundNormal=34,229,139
ForegroundNormal=14,17,16

[Colors:Tooltip]
BackgroundNormal=14,17,16
ForegroundNormal=232,239,234

[WM]
activeBackground=14,17,16
activeForeground=232,239,234
inactiveBackground=21,26,24
inactiveForeground=139,154,147
"""


def preview_theme_install(entry: ThemeEntry) -> list[str]:
    if entry.raw.get("preinstalled"):
        return [f"# {entry.id}: already in system (apply only)"]
    if entry.raw.get("inline") == "palette":
        return [f"write {theme_target_dir(entry) / entry.folder} (VECORE dark-green color scheme)"]
    src = entry.raw.get("repo_file") or entry.raw.get("download") or "?"
    steps = []
    if entry.sha256:
        steps.append(f"verify sha256 {entry.sha256[:12]}…")
    steps.append(f"extract {src} → {theme_target_dir(entry)}")
    return steps


def theme_install(entry: ThemeEntry, *, dry_run: bool = False) -> dict[str, Any]:
    if entry.raw.get("preinstalled"):
        return {"ok": True, "id": entry.id, "note": "preinstalled", "steps": preview_theme_install(entry)}
    if dry_run:
        return {"ok": True, "id": entry.id, "dry_run": True, "steps": preview_theme_install(entry)}
    base = theme_target_dir(entry)
    if entry.raw.get("inline") == "palette":
        base.mkdir(parents=True, exist_ok=True)
        dest = base / entry.folder
        dest.write_text(_palette_colors_text(), encoding="utf-8")
        return {"ok": True, "id": entry.id, "dest": str(dest), "files": 1}
    repo_file = entry.raw.get("repo_file")
    if repo_file:
        p = REPO_ROOT / str(repo_file)
        if not p.exists():
            raise ArchiveError(f"theme archive missing: {repo_file}")
        data = p.read_bytes()
    else:
        download = str(entry.raw.get("download") or "")
        if download.startswith(("http://", "https://")):
            if not entry.sha256:
                raise ArchiveError("download without sha256 is disabled for safety")
            data = fetch_bytes(download)
        elif download and Path(download).exists():
            data = Path(download).read_bytes()
        else:
            raise ArchiveError(f"no download source for theme {entry.id}")
    res = install_from_bytes(data, base, expected_sha256=entry.sha256, strip_root=False)
    return {"ok": True, "id": entry.id, **res}


def _current_gsetting(schema: str, key: str) -> str | None:
    res = run(["gsettings", "get", schema, key])
    if not res.ok:
        return None
    v = res.stdout.strip()
    return v[1:-1] if v.startswith("'") and v.endswith("'") else v


def _kde_value(file: str, group: str, key: str) -> str | None:
    if not which("kreadconfig6"):
        return None
    res = run(["kreadconfig6", "--file", file, "--group", group, "--key", key])
    return res.stdout.strip() if res.ok else None


def preview_theme_apply(entry: ThemeEntry, env: Any) -> list[str]:
    steps: list[str] = []
    if env.desktop == "gnome":
        for setting, key in (
            ("gtk-theme", "gtk-theme"),
            ("icon-theme", "icon-theme"),
            ("cursor-theme", "cursor-theme"),
            ("color-scheme", "color-scheme"),
        ):
            val = entry.settings.get(setting)
            if val:
                steps.append(f"gsettings set org.gnome.desktop.interface {key} '{val}'")
    elif env.desktop == "kde":
        for key, group in (("ColorScheme", "General"), ("LookAndFeelPackage", "KDE")):
            val = entry.settings.get(key)
            if val:
                steps.append(f"kwriteconfig6 --file kdeglobals --group {group} --key {key} {val}")
        if which("qdbus6"):
            steps.append("qdbus6 org.kde.KWin /KWin reconfigure")
    return steps


def theme_apply(entry: ThemeEntry, env: Any, store: Any, *, dry_run: bool = False) -> dict[str, Any]:
    cmds = preview_theme_apply(entry, env)
    if dry_run:
        return {"ok": True, "dry_run": True, "id": entry.id, "commands": cmds}
    ok_all = True
    errors: list[str] = []
    if env.desktop == "gnome":
        for key in ("gtk-theme", "icon-theme", "cursor-theme", "color-scheme"):
            val = entry.settings.get(key)
            if not val:
                continue
            cur = _current_gsetting("org.gnome.desktop.interface", key)
            if cur is not None:
                store.remember(f"gsettings:org.gnome.desktop.interface:{key}", cur, backend="gsettings")
            res = run(["gsettings", "set", "org.gnome.desktop.interface", key, val])
            if not res.ok:
                ok_all = False
                errors.append(f"{key}: {res.text}")
    elif env.desktop == "kde":
        for key, group in (("ColorScheme", "General"), ("LookAndFeelPackage", "KDE")):
            val = entry.settings.get(key)
            if not val:
                continue
            cur = _kde_value("kdeglobals", group, key)
            if cur is not None:
                store.remember(f"kde:kdeglobals:{group}:{key}", cur, backend="kwriteconfig6")
            res = run(["kwriteconfig6", "--file", "kdeglobals", "--group", group, "--key", key, val])
            if not res.ok:
                ok_all = False
                errors.append(f"{key}: {res.text}")
        for binary in ("qdbus6", "qdbus"):
            if which(binary):
                run([binary, "org.kde.KWin", "/KWin", "reconfigure"])
                break
    store.log(f"theme:{entry.id}", "apply", ok_all, "; ".join(errors), "; ".join(cmds[:2]))
    return {"ok": ok_all, "id": entry.id, "commands": cmds, "errors": errors}


def themes_revert(store: Any, *, dry_run: bool = False) -> list[str]:
    keys = (
        "gsettings:org.gnome.desktop.interface:gtk-theme",
        "gsettings:org.gnome.desktop.interface:icon-theme",
        "gsettings:org.gnome.desktop.interface:cursor-theme",
        "gsettings:org.gnome.desktop.interface:color-scheme",
        "kde:kdeglobals:General:ColorScheme",
        "kde:kdeglobals:KDE:LookAndFeelPackage",
    )
    done: list[str] = []
    for key in keys:
        if not store.has(key):
            continue
        orig = store.original(key)
        if key.startswith("gsettings:"):
            parts = key.split(":")
            cmd = ["gsettings", "set", parts[1], ":".join(parts[2:]), str(orig)]
            desc = " ".join(cmd)
            if dry_run:
                done.append(desc)
                continue
            res = run(cmd)
            if res.ok:
                store.forget(key)
            done.append(desc if res.ok else f"{desc}: {res.text}")
        elif key.startswith("kde:"):
            _, fname, group, kkey = key.split(":", 3)
            cmd = ["kwriteconfig6", "--file", fname, "--group", group, "--key", kkey, str(orig)]
            desc = " ".join(cmd)
            if dry_run:
                done.append(desc)
                continue
            res = run(cmd)
            if res.ok:
                store.forget(key)
            done.append(desc if res.ok else f"{desc}: {res.text}")
    if not dry_run and done:
        for binary in ("qdbus6", "qdbus"):
            if which(binary):
                run([binary, "org.kde.KWin", "/KWin", "reconfigure"])
                break
        store.log("theme", "revert", True, "")
    return done


def theme_remove(entry: ThemeEntry) -> dict[str, Any]:
    if entry.raw.get("preinstalled"):
        return {"ok": False, "error": "preinstalled theme is not removed"}
    if not entry.folder:
        return {"ok": False, "error": "empty folder"}
    target = theme_target_dir(entry) / entry.folder
    try:
        if target.is_dir():
            shutil.rmtree(target)
        elif target.exists():
            target.unlink()
        else:
            return {"ok": True, "note": "not installed"}
        return {"ok": True, "removed": str(target)}
    except OSError as exc:
        return {"ok": False, "error": str(exc)}


# ============================== расширения =================================
@dataclass
class ExtensionEntry:
    id: str
    type: str
    de: tuple[str, ...]
    group: str
    name: dict[str, str]
    description: dict[str, str]
    shell_version: list[str]
    url: str
    download: str
    sha256: str
    preinstalled: bool
    disable_in_game: bool
    raw: dict[str, Any]

    def localized(self, key: str, lang: str = "en") -> str:
        val = getattr(self, key)
        if isinstance(val, dict):
            return val.get(lang) or val.get("en") or self.id
        return str(val or "")


def load_extension_catalog() -> list[ExtensionEntry]:
    path = CATALOG_DIR / "extensions.json"
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    out: list[ExtensionEntry] = []
    for item in raw.get("extensions") or []:
        if not isinstance(item, dict) or not item.get("id"):
            continue
        out.append(
            ExtensionEntry(
                id=str(item["id"]),
                type=str(item.get("type") or "gnome"),
                de=tuple(item.get("de") or ("gnome",)),
                group=str(item.get("group") or ""),
                name=dict(item.get("name") or {"en": item["id"]}),
                description=dict(item.get("description") or {}),
                shell_version=[str(v) for v in (item.get("shell_version") or [])],
                url=str(item.get("url") or ""),
                download=str(item.get("download") or ""),
                sha256=str(item.get("sha256") or ""),
                preinstalled=bool(item.get("preinstalled", False)),
                disable_in_game=bool(item.get("disable_in_game", False)),
                raw=item,
            )
        )
    return out


def extension_groups() -> list[dict[str, Any]]:
    path = CATALOG_DIR / "extensions.json"
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
        return list(raw.get("groups") or [])
    except (OSError, ValueError):
        return []


def shell_version() -> str:
    res = run(["gnome-shell", "--version"])
    if not res.ok:
        return ""
    m = re.search(r"(\d+(?:\.\d+)?)", res.stdout)
    return m.group(1) if m else ""


def plasma_version() -> str:
    res = run(["plasmashell", "--version"])
    if not res.ok:
        return ""
    m = re.search(r"(\d+(?:\.\d+)?)", res.stdout)
    return m.group(1) if m else ""


def version_compatible(entry: ExtensionEntry, current: str | None = None) -> bool:
    if not entry.shell_version:
        return True
    if entry.type == "kwin":
        cur = (current if current is not None else plasma_version()).split(".")[0]
    else:
        cur = (current if current is not None else shell_version()).split(".")[0]
    if not cur:
        return True
    return cur in {v.split(".")[0] for v in entry.shell_version}


# --- флаг disable_in_game (extensions_rules.json) --------------------------
def load_extensions_rules() -> dict[str, Any]:
    try:
        raw = json.loads(extensions_rules_path().read_text(encoding="utf-8"))
        return raw if isinstance(raw, dict) else {"disable_in_game": []}
    except (OSError, ValueError):
        return {"disable_in_game": []}


def save_extensions_rules(data: dict[str, Any]) -> None:
    p = extensions_rules_path()
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def load_disable_in_game() -> list[str]:
    return [str(u) for u in (load_extensions_rules().get("disable_in_game") or [])]


def set_disable_in_game(uuid: str, flag: bool) -> list[str]:
    data = load_extensions_rules()
    cur = set(data.get("disable_in_game") or [])
    if flag:
        cur.add(uuid)
    else:
        cur.discard(uuid)
    data["disable_in_game"] = sorted(cur)
    save_extensions_rules(data)
    return data["disable_in_game"]


def toggle_disable_in_game(uuid: str) -> list[str]:
    cur = set(load_disable_in_game())
    return set_disable_in_game(uuid, uuid not in cur)


# --- проблемные расширения --------------------------------------------------
def _bad_path() -> Path:
    return config_dir() / BAD_FILE


def load_bad_extensions() -> dict[str, Any]:
    try:
        raw = json.loads(_bad_path().read_text(encoding="utf-8"))
        return raw if isinstance(raw, dict) else {}
    except (OSError, ValueError):
        return {}


def mark_bad_extension(uuid: str, reason: str = "") -> None:
    data = load_bad_extensions()
    data[uuid] = {"reason": reason or "did not activate", "ts": round(time.time(), 3)}
    p = _bad_path()
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def clear_bad_extension(uuid: str) -> None:
    data = load_bad_extensions()
    if data.pop(uuid, None) is not None:
        p = _bad_path()
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


# --- состояние расширений GNOME ---------------------------------------------
def _gnome_uuids(flag: str | None = None) -> list[str]:
    if not which("gnome-extensions"):
        return []
    cmd = ["gnome-extensions", "list"] + ([flag] if flag else [])
    res = run(cmd, timeout=10)
    if not res.ok:
        return []
    return [line.strip() for line in res.stdout.splitlines() if line.strip()]


def installed_uuids() -> list[str]:
    return _gnome_uuids()


def enabled_uuids() -> set[str]:
    return set(_gnome_uuids("--enabled"))


def extension_name(uuid: str) -> str:
    info = run(["gnome-extensions", "info", uuid], timeout=10)
    if info.ok:
        for line in info.stdout.splitlines():
            if line.strip().startswith("Name:"):
                return line.split(":", 1)[1].strip() or uuid
    return uuid


def extension_location(uuid: str) -> str:
    user_dir = extensions_user_dir() / uuid
    return "user" if user_dir.is_dir() else "system"


def installed_extensions() -> list[dict[str, Any]]:
    flags = set(load_disable_in_game())
    bad = load_bad_extensions()
    enabled = enabled_uuids()
    rows: list[dict[str, Any]] = []
    for uuid in installed_uuids():
        rows.append(
            {
                "uuid": uuid,
                "name": extension_name(uuid),
                "enabled": uuid in enabled,
                "location": extension_location(uuid),
                "disableInGame": uuid in flags,
                "bad": uuid in bad,
                "badReason": (bad.get(uuid) or {}).get("reason", ""),
            }
        )
    return rows


def set_gnome_extension(uuid: str, enable: bool) -> tuple[bool, str]:
    """Поочерёдное включение/выключение с паузой и проверкой статуса."""
    action = "enable" if enable else "disable"
    res = run(["gnome-extensions", action, uuid], timeout=15)
    if not res.ok:
        return False, res.text or f"gnome-extensions {action} failed"
    deadline = time.time() + 3.0
    while time.time() < deadline:
        if (uuid in enabled_uuids()) == enable:
            return True, "ok"
        time.sleep(0.25)
    return False, f"extension {uuid} did not become {'enabled' if enable else 'disabled'}"


def apply_gnome_extensions_staged(changes: dict[str, bool]) -> list[dict[str, Any]]:
    results: list[dict[str, Any]] = []
    for uuid, enable in changes.items():
        ok, msg = set_gnome_extension(uuid, bool(enable))
        if ok:
            if enable:
                clear_bad_extension(uuid)
            results.append({"uuid": uuid, "ok": True, "enable": bool(enable), "detail": msg})
        else:
            if enable:
                # откат: пробуем сразу выключить обратно и помечаем проблемным
                run(["gnome-extensions", "disable", uuid], timeout=10)
            mark_bad_extension(uuid, msg)
            results.append({"uuid": uuid, "ok": False, "enable": bool(enable), "detail": msg, "bad": True})
        time.sleep(0.15)
    return results


def toggle_extension(uuid: str, enable: bool) -> dict[str, Any]:
    staged = apply_gnome_extensions_staged({uuid: bool(enable)})
    return staged[0] if staged else {"uuid": uuid, "ok": False, "detail": "no result"}


def preview_extension_install(entry: ExtensionEntry) -> list[str]:
    steps = [f"shell/plasma version: {shell_version() if entry.type == 'gnome' else plasma_version() or 'unknown'} -> compatible: {version_compatible(entry)}"]
    if entry.preinstalled and entry.id in installed_uuids():
        steps.append(f"already installed: {entry.id}")
    elif entry.raw.get("repo_file"):
        steps.append(f"verify sha256 {entry.sha256[:12]}…")
        steps.append(f"extract {entry.raw['repo_file']} → {extensions_user_dir() / entry.id}")
        steps.append(f"gnome-extensions enable {entry.id} (с проверкой статуса)")
    elif entry.download and entry.sha256:
        steps.append(f"verify sha256 {entry.sha256[:12]}…")
        steps.append(f"gnome-extensions install {entry.download}")
        steps.append(f"gnome-extensions enable {entry.id}")
    else:
        steps.append(f"no verified archive in catalog; open {entry.url or 'extensions.gnome.org'}")
    return steps


def install_extension_zip(zip_path: Path, *, dry_run: bool = False) -> dict[str, Any]:
    """Установка GNOME-расширения из .zip в user-space с проверкой пути и UUID."""
    if dry_run:
        return {"ok": True, "dry_run": True, "steps": [f"extract {zip_path.name} → {extensions_user_dir()}", "gnome-extensions enable <uuid>"]}
    try:
        data = zip_path.read_bytes()
        with zipfile.ZipFile(io.BytesIO(data)) as zf:
            names = zf.namelist()
            meta_name = next((n for n in names if n == "metadata.json" or n.endswith("/metadata.json")), None)
            if not meta_name:
                return {"ok": False, "error": "metadata.json not found in archive"}
            meta = json.loads(zf.read(meta_name).decode("utf-8"))
        uuid = str(meta.get("uuid") or "").strip()
        if not uuid or "/" in uuid or ".." in uuid:
            return {"ok": False, "error": "invalid extension uuid"}
        versions = [str(v) for v in (meta.get("shell-version") or [])]
        cur = shell_version().split(".")[0]
        if versions and cur and cur not in {v.split(".")[0] for v in versions}:
            return {"ok": False, "error": f"extension not compatible with GNOME Shell {shell_version()}"}
        target = extensions_user_dir() / uuid
        if target.exists():
            shutil.rmtree(target)
        # архивы расширений кладут файлы в корень; если есть общая папка — в metadata.json путь
        strip_root = meta_name != "metadata.json"
        extract_zip_bytes(data, target, strip_root=strip_root)
        staged = apply_gnome_extensions_staged({uuid: True})
        ok = bool(staged and staged[0].get("ok"))
        if not ok:
            run(["gnome-extensions", "disable", uuid], timeout=10)
            mark_bad_extension(uuid, "failed to enable after install")
            return {"ok": False, "uuid": uuid, "error": "extension failed to activate; disabled and marked bad", "staged": staged}
        clear_bad_extension(uuid)
        return {"ok": True, "uuid": uuid, "staged": staged}
    except (ArchiveError, zipfile.BadZipFile, ValueError, OSError) as exc:
        return {"ok": False, "error": str(exc)}


def extension_install(entry: ExtensionEntry, *, dry_run: bool = False) -> dict[str, Any]:
    steps = preview_extension_install(entry)
    if not version_compatible(entry):
        return {"ok": False, "id": entry.id, "error": "incompatible shell-version", "steps": steps}
    if entry.preinstalled and entry.id in installed_uuids():
        return {"ok": True, "id": entry.id, "note": "already installed", "steps": steps}
    if dry_run:
        return {"ok": True, "id": entry.id, "dry_run": True, "steps": steps}
    if entry.type == "kwin":
        if not entry.download or not entry.sha256:
            return {"ok": False, "id": entry.id, "error": "no verified archive in catalog", "steps": steps}
        data = fetch_bytes(entry.download)
        if sha256_bytes(data).lower() != entry.sha256.lower():
            return {"ok": False, "id": entry.id, "error": "sha256 mismatch"}
        tmp = Path("/tmp") / f"vecore-{entry.id}.tar.gz"
        tmp.write_bytes(data)
        res = run(["kpackagetool6", "--type", "KWin/Script", "--install", str(tmp)], timeout=60)
        tmp.unlink(missing_ok=True)
        return {"ok": res.ok, "id": entry.id, "error": "" if res.ok else res.text}
    repo_file = entry.raw.get("repo_file")
    if repo_file:
        p = REPO_ROOT / str(repo_file)
        if not p.exists():
            return {"ok": False, "id": entry.id, "error": "archive missing in repo"}
        if entry.sha256 and sha256_file(p).lower() != entry.sha256.lower():
            return {"ok": False, "id": entry.id, "error": "sha256 mismatch"}
        return install_extension_zip(p)
    if entry.download and entry.sha256:
        data = fetch_bytes(entry.download)
        if sha256_bytes(data).lower() != entry.sha256.lower():
            return {"ok": False, "id": entry.id, "error": "sha256 mismatch"}
        tmp = Path("/tmp") / f"vecore-{entry.id}.zip"
        tmp.write_bytes(data)
        res = install_extension_zip(tmp)
        tmp.unlink(missing_ok=True)
        return res
    return {"ok": False, "id": entry.id, "error": "no verified archive in catalog", "steps": steps}


def extension_remove(uuid: str, ext_type: str = "gnome", *, dry_run: bool = False) -> dict[str, Any]:
    if dry_run:
        return {"ok": True, "dry_run": True, "steps": [f"gnome-extensions uninstall {uuid}"]}
    if ext_type == "kwin":
        res = run(["kpackagetool6", "--type", "KWin/Script", "--remove", uuid], timeout=20)
        return {"ok": res.ok, "id": uuid, "error": "" if res.ok else res.text}
    res = run(["gnome-extensions", "uninstall", uuid], timeout=20)
    if res.ok:
        return {"ok": True, "id": uuid}
    # fallback: удалить только пользовательскую папку (системные не трогаем)
    target = extensions_user_dir() / uuid
    if target.is_dir():
        shutil.rmtree(target)
        return {"ok": True, "id": uuid, "note": "removed user directory"}
    return {"ok": False, "id": uuid, "error": res.text or "not removable"}


# ============================= райс-паки ==================================
@dataclass
class Pack:
    id: str
    name: dict[str, str]
    description: dict[str, str]
    tweaks: dict[str, Any]
    themes: dict[str, Any]
    extensions: dict[str, Any]
    raw: dict[str, Any]
    builtin: bool = False
    source: Path | None = None


def _i18n(val: Any, default: str) -> dict[str, str]:
    if isinstance(val, dict):
        return {str(k): str(v) for k, v in val.items()}
    if isinstance(val, str) and val:
        return {"ru": val, "en": val}
    return {"ru": default, "en": default}


def _slug(text: str) -> str:
    return "".join(c if c.isalnum() or c in "-_" else "-" for c in text.lower()).strip("-") or "pack"


def _parse_pack(path: Path, builtin: bool) -> Pack | None:
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if not isinstance(raw, dict) or not raw.get("id"):
        return None
    return Pack(
        id=_slug(str(raw["id"])),
        name=_i18n(raw.get("name"), str(raw["id"])),
        description=_i18n(raw.get("description"), ""),
        tweaks=dict(raw.get("tweaks") or {}),
        themes=dict(raw.get("themes") or {}),
        extensions=dict(raw.get("extensions") or {}),
        raw=raw,
        builtin=builtin,
        source=path,
    )


def load_packs() -> list[Pack]:
    packs: dict[str, Pack] = {}
    # встроенные: catalog/packs.json → файлы packs/*.vecore.json
    idx = CATALOG_DIR / "packs.json"
    try:
        raw = json.loads(idx.read_text(encoding="utf-8"))
        for item in raw.get("packs") or []:
            f = item.get("file")
            if not f:
                continue
            p = _parse_pack(REPO_ROOT / str(f), True)
            if p:
                packs[p.id] = p
    except (OSError, ValueError):
        pass
    if PACKS_DIR.is_dir():
        for path in sorted(PACKS_DIR.glob("*.vecore.json")):
            p = _parse_pack(path, True)
            if p:
                packs.setdefault(p.id, p)
    up = user_packs_dir()
    if up.is_dir():
        for path in sorted(up.glob("*.vecore.json")):
            p = _parse_pack(path, False)
            if p:
                packs[p.id] = p
    return list(packs.values())


def pack_preview(pack: Pack, env: Any) -> list[str]:
    lines: list[str] = []
    for tid, val in pack.tweaks.items():
        lines.append(f"tweak {tid} = {val}")
    for tid in (pack.themes.get("install_apply") or []):
        lines.append(f"theme {tid}: install/apply")
    for uuid, en in pack.extensions.items():
        lines.append(f"extension {uuid}: {'enable' if en else 'disable'} (staged)")
    return lines


def pack_import(path: Path) -> Pack:
    raw = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(raw, dict) or not raw.get("id"):
        raise ValueError("invalid pack: missing 'id'")
    if not any(k in raw for k in ("tweaks", "themes", "extensions")):
        raise ValueError("invalid pack: need tweaks/themes/extensions")
    raw["format"] = "vecore-pack/v1"
    pid = _slug(str(raw["id"]))
    raw["id"] = pid
    up = user_packs_dir()
    up.mkdir(parents=True, exist_ok=True)
    dest = up / f"{pid}.vecore.json"
    dest.write_text(json.dumps(raw, ensure_ascii=False, indent=2), encoding="utf-8")
    pack = _parse_pack(dest, False)
    if pack is None:
        raise ValueError("invalid pack")
    return pack


def pack_delete(pack_id: str) -> bool:
    up = user_packs_dir()
    if not up.is_dir():
        return False
    for path in up.glob("*.vecore.json"):
        p = _parse_pack(path, False)
        if p and p.id == pack_id:
            path.unlink()
            return True
    return False


def pack_export(pack: Pack, destination: Path) -> Path:
    data = {
        "format": "vecore-pack/v1",
        "id": pack.id,
        "name": pack.name,
        "description": pack.description,
        "tweaks": pack.tweaks,
        "themes": pack.themes,
        "extensions": pack.extensions,
        "exported_by": "vecore",
    }
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    return destination


def pack_apply(pack: Pack, engine: Any) -> list[Any]:
    from .presets import Preset

    preset = Preset(
        id=f"pack:{pack.id}",
        name=pack.name,
        description=pack.description,
        tweaks=pack.tweaks,
        themes=pack.themes,
        extensions=pack.extensions,
        session_flag=bool(pack.raw.get("session_flag", False)),
    )
    return engine.apply_preset(preset)
