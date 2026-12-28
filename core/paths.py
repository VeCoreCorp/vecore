"""Пути пользователя: только Path.home() и XDG-переменные, без личных путей в коде."""
from __future__ import annotations

import os
from pathlib import Path


def home() -> Path:
    return Path.home()


def _base(env_var: str, fallback: str) -> Path:
    val = os.environ.get(env_var)
    return Path(val) if val else home() / fallback


def config_base() -> Path:
    return _base("XDG_CONFIG_HOME", ".config")


def data_base() -> Path:
    return _base("XDG_DATA_HOME", ".local/share")


def config_dir() -> Path:
    from . import CONFIG_APP_DIR

    return config_base() / CONFIG_APP_DIR


def snapshots_path() -> Path:
    return config_dir() / "snapshots.json"


def session_flag_path() -> Path:
    return config_dir() / "active-game-session.json"


def autopilot_config_path() -> Path:
    return config_dir() / "autopilot.json"


def extensions_rules_path() -> Path:
    return config_dir() / "extensions_rules.json"


def user_packs_dir() -> Path:
    return config_dir() / "packs"


def user_rules_dir() -> Path:
    return config_dir() / "rules"


def themes_dir() -> Path:
    return data_base() / "themes"


def icons_dir() -> Path:
    return data_base() / "icons"


def color_schemes_dir() -> Path:
    return data_base() / "color-schemes"


def plasma_dir() -> Path:
    return data_base() / "plasma"


def extensions_user_dir() -> Path:
    return data_base() / "gnome-shell" / "extensions"


def autostart_dir() -> Path:
    return config_base() / "autostart"
