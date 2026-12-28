"""Двуязычные строки VECORE (RU + EN). EN по умолчанию для не-русских локалей."""
from __future__ import annotations

import os

STRINGS: dict[str, dict[str, str]] = {
    "app.title": {"ru": "VECORE", "en": "VECORE"},
    "app.slogan": {"ru": "Выбери, как жить компу", "en": "Pick how your rig runs"},
    "app.badge": {"ru": "ALPHA", "en": "ALPHA"},
    "nav.home": {"ru": "Основные", "en": "Home"},
    "nav.visual": {"ru": "Визуал", "en": "Visual"},
    "nav.extensions": {"ru": "Расширения", "en": "Extensions"},
    "nav.themes": {"ru": "Темы", "en": "Themes"},
    "nav.power": {"ru": "Питание и игры", "en": "Power & gaming"},
    "nav.audit": {"ru": "Аудит и автопилот", "en": "Audit & autopilot"},
    "search.placeholder": {"ru": "Поиск настроек…", "en": "Search tweaks…"},
    "section.search": {"ru": "Результаты поиска", "en": "Search results"},
    "home.big_normal": {"ru": "ОБЫЧНЫЙ", "en": "NORMAL"},
    "home.big_games": {"ru": "ИГРЫ", "en": "GAMES"},
    "status.now": {"ru": "СЕЙЧАС", "en": "NOW"},
    "status.power": {"ru": "ПИТАНИЕ", "en": "POWER"},
    "preset.normal": {"ru": "ОБЫЧНЫЙ", "en": "NORMAL"},
    "preset.games": {"ru": "ИГРЫ", "en": "GAMES"},
    "preset.custom": {"ru": "СВОЙ ПРОФИЛЬ", "en": "CUSTOM PROFILE"},
    "btn.apply": {"ru": "Применить", "en": "Apply"},
    "btn.revert": {"ru": "Откатить", "en": "Revert"},
    "btn.revert_all": {"ru": "Вернуть всё как было", "en": "Revert everything"},
    "btn.show_commands": {"ru": "Показать команды", "en": "Show commands"},
    "btn.copy_report": {"ru": "Скопировать отчёт", "en": "Copy report"},
    "btn.refresh": {"ru": "Обновить", "en": "Refresh"},
    "btn.install": {"ru": "Установить", "en": "Install"},
    "btn.remove": {"ru": "Удалить", "en": "Remove"},
    "btn.settings": {"ru": "Настройки", "en": "Settings"},
    "btn.export": {"ru": "Экспорт", "en": "Export"},
    "btn.import": {"ru": "Импорт", "en": "Import"},
    "btn.close": {"ru": "Закрыть", "en": "Close"},
    "btn.cancel": {"ru": "Отмена", "en": "Cancel"},
    "tabs.installed": {"ru": "Установленные", "en": "Installed"},
    "tabs.library": {"ru": "Библиотека", "en": "Library"},
    "tabs.packs": {"ru": "Райс-паки", "en": "Rice packs"},
    "audit.title": {"ru": "Аудит системы", "en": "System audit"},
    "audit.advise": {"ru": "Только советовать", "en": "Advise only"},
    "audit.ask": {"ru": "Спрашивать", "en": "Ask"},
    "audit.auto": {"ru": "Автопилот", "en": "Autopilot"},
    "audit.observed": {"ru": "Замечено", "en": "Observed"},
    "audit.gain": {"ru": "Что улучшит", "en": "What it improves"},
    "audit.command": {"ru": "Команда", "en": "Command"},
    "audit.recs": {"ru": "Рекомендации", "en": "Recommendations"},
    "audit.none": {"ru": "Рекомендаций нет — система в порядке", "en": "No recommendations — system is fine"},
    "audit.crash": {"ru": "Найдена незавершённая игровая сессия", "en": "Unfinished game session found"},
    "audit.recover": {"ru": "Откатить и восстановить", "en": "Roll back and restore"},
    "audit.history": {"ru": "История откатов и действий", "en": "History & rollbacks"},
    "audit.automation": {"ru": "Режим автоматизации", "en": "Automation mode"},
    "audit.autopilot": {"ru": "Автопилот", "en": "Autopilot"},
    "audit.running": {"ru": "работает", "en": "running"},
    "audit.stopped": {"ru": "остановлен", "en": "stopped"},
    "audit.hysteresis": {"ru": "Задержка против мигания, сек", "en": "Anti-flicker delay, sec"},
    "audit.battery": {"ru": "Реакция на батарею", "en": "React to battery"},
    "audit.report": {"ru": "Обезличенный отчёт", "en": "Anonymized report"},
    "ext.disable_in_game": {"ru": "Гасить в ИГРЫ", "en": "Disable in GAMES"},
    "ext.bad": {"ru": "проблемное", "en": "problem"},
    "ext.compatible": {"ru": "совместимо", "en": "compatible"},
    "ext.incompatible": {"ru": "несовместимо", "en": "incompatible"},
    "ext.user": {"ru": "пользовательское", "en": "user"},
    "ext.system": {"ru": "системное", "en": "system"},
    "ext.install_zip": {"ru": "Установить из .zip", "en": "Install from .zip"},
    "ext.commands": {"ru": "Команды", "en": "Commands"},
    "themes.installed": {"ru": "Установленные темы", "en": "Installed themes"},
    "themes.library": {"ru": "Библиотека тем", "en": "Theme library"},
    "themes.revert": {"ru": "Вернуть прошлую тему", "en": "Restore previous theme"},
    "themes.apply": {"ru": "Применить", "en": "Apply"},
    "themes.install": {"ru": "Установить", "en": "Install"},
    "themes.remove": {"ru": "Удалить", "en": "Remove"},
    "themes.preinstalled": {"ru": "в системе", "en": "in system"},
    "themes.commands": {"ru": "Команды", "en": "Commands"},
    "themes.empty": {"ru": "Установленных тем пока нет", "en": "No installed themes yet"},
    "packs.apply": {"ru": "Применить райс-пак", "en": "Apply rice pack"},
    "packs.import": {"ru": "Импорт .vecore.json", "en": "Import .vecore.json"},
    "packs.empty": {"ru": "Райс-паков пока нет", "en": "No rice packs yet"},
    "packs.commands": {"ru": "Команды", "en": "Commands"},
    "power.falcond": {
        "ru": "Обнаружен falcond (Nobara): VECORE не перетирает его профиль питания.",
        "en": "falcond (Nobara) detected: VECORE will not override its power profile.",
    },
    "root.warning": {
        "ru": "Твик меняет системный параметр и запросит пароль через pkexec.",
        "en": "This tweak changes a system parameter and asks for a password via pkexec.",
    },
    "root.confirm": {"ru": "Понятно, применить", "en": "Understood, apply"},
    "demo.badge": {"ru": "ДЕМО", "en": "DEMO"},
    "toast.done": {"ru": "Готово", "en": "Done"},
    "toast.reverted": {"ru": "Исходные значения восстановлены", "en": "Original values restored"},
    "toast.nothing": {"ru": "Нечего откатывать", "en": "Nothing to revert"},
    "tweak.unavailable": {"ru": "Недоступно в этом окружении", "en": "Not available in this environment"},
}


def detect_lang() -> str:
    """RU только при русской локали; для всех остальных систем — EN по умолчанию."""
    for var in ("LC_ALL", "LC_MESSAGES", "LANG", "LANGUAGE"):
        val = (os.environ.get(var) or "").lower()
        if val:
            return "ru" if val.startswith("ru") else "en"
    return "en"


def t(key: str, lang: str = "en") -> str:
    item = STRINGS.get(key)
    if not item:
        return key
    return item.get(lang) or item.get("en") or key
