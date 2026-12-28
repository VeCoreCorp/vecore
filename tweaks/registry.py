"""Реестр твиков VECORE: обходит tweaks/{gnome,kde,audio,games}."""
from __future__ import annotations

import importlib
import inspect
import pkgutil
from typing import Any

from .base import Tweak, TweakContext

SUBPACKAGES = ("gnome", "kde", "audio", "games")
SKIP_FILES = ("__init__", "common", "base", "registry")


def discover_classes() -> list[type[Tweak]]:
    from .base import Tweak as BaseTweak

    found: list[type[Tweak]] = []
    for sub in SUBPACKAGES:
        try:
            pkg = importlib.import_module(f"tweaks.{sub}")
        except Exception:  # noqa: BLE001
            continue
        for mod in pkgutil.iter_modules(pkg.__path__):
            if mod.name in SKIP_FILES:
                continue
            try:
                module = importlib.import_module(f"tweaks.{sub}.{mod.name}")
            except Exception:  # noqa: BLE001
                continue
            for _, obj in inspect.getmembers(module, inspect.isclass):
                if (
                    issubclass(obj, BaseTweak)
                    and obj is not BaseTweak
                    and obj.__module__ == module.__name__
                    and getattr(obj, "id", "")
                    and not getattr(obj, "dynamic", False)
                ):
                    found.append(obj)
    return sorted(found, key=lambda c: (getattr(c, "order", 100), c.id))


def installed_gnome_extensions() -> list[tuple[str, str]]:
    from core.installer import extension_name, installed_uuids

    return [(uuid, extension_name(uuid)) for uuid in installed_uuids()]


class Registry:
    def __init__(self, env: Any, store: Any, dry_run: bool = False) -> None:
        self.env = env
        self.store = store
        self.dry_run = dry_run
        self.ctx = TweakContext(env=env, store=store, dry_run=dry_run)
        self._tweaks: dict[str, Tweak] = {}
        self._classes: dict[str, type[Tweak]] = {}
        self._build()

    def _build(self) -> None:
        for cls in discover_classes():
            if not cls.available(self.env):
                continue
            self._classes[cls.id] = cls
            self._tweaks[cls.id] = cls(self.ctx)

        if self.env.has("gnome-extensions") and self.env.has("gsettings") and self.env.desktop == "gnome":
            try:
                from .gnome.extension import GnomeExtensionTweak

                for uuid, name in installed_gnome_extensions():
                    tw = GnomeExtensionTweak(self.ctx, uuid, name)
                    self._classes[tw.id] = GnomeExtensionTweak
                    self._tweaks[tw.id] = tw
            except Exception:  # noqa: BLE001
                pass

    def all(self) -> list[Tweak]:
        return sorted(self._tweaks.values(), key=lambda t: (getattr(t, "order", 100), t.id))

    def get(self, tweak_id: str) -> Tweak | None:
        return self._tweaks.get(tweak_id)

    def ids(self) -> list[str]:
        return [t.id for t in self.all()]

    def fresh(self, tweak_id: str, dry_run: bool = False) -> Tweak | None:
        cls = self._classes.get(tweak_id)
        if cls is None:
            return None
        ctx = TweakContext(env=self.env, store=self.store, dry_run=dry_run)
        if tweak_id.startswith("gnome.extension:"):
            uuid = tweak_id.split(":", 1)[1]
            existing = self._tweaks.get(tweak_id)
            name = existing.title.get("en") if existing else uuid
            return cls(ctx, uuid, name)
        return cls(ctx)
