pragma Singleton
import QtQuick

QtObject {
    // Палитра VECORE
    readonly property color bg: "#0E1110"
    readonly property color sidebar: "#0B0E0D"
    readonly property color card: "#151A18"
    readonly property color cardHover: "#1B221F"
    readonly property color border: "#232C28"
    readonly property color borderHover: "#2F3B35"
    readonly property color text: "#E8EFEA"
    readonly property color white: "#FFFFFF"
    readonly property color muted: "#8B9A93"
    readonly property color hint: "#5E6B64"
    readonly property color accent: "#22E58B"
    readonly property color accentBg: "#122A20"
    readonly property color warn: "#E5C07B"

    readonly property string font: "Marvin"
    property string lang: "en"

    readonly property var _strings: ({
        "app.title": ["VECORE", "VECORE"],
        "app.slogan": ["Выбери, как жить компу", "Pick how your rig runs"],
        "app.badge": ["ALPHA", "ALPHA"],
        "demo.badge": ["ДЕМО", "DEMO"],
        "nav.home": ["Основные", "Home"],
        "nav.visual": ["Визуал", "Visual"],
        "nav.extensions": ["Расширения", "Extensions"],
        "nav.themes": ["Темы", "Themes"],
        "nav.power": ["Питание и игры", "Power & gaming"],
        "nav.audit": ["Аудит и автопилот", "Audit & autopilot"],
        "search.placeholder": ["Поиск настроек…", "Search tweaks…"],
        "status.now": ["СЕЙЧАС", "NOW"],
        "status.power": ["ПИТАНИЕ", "POWER"],
        "btn.apply": ["Применить", "Apply"],
        "btn.revert": ["Откатить", "Revert"],
        "btn.revert_all": ["Вернуть всё как было", "Revert everything"],
        "btn.show_commands": ["Показать команды", "Show commands"],
        "btn.copy_report": ["Скопировать отчёт", "Copy report"],
        "btn.refresh": ["Обновить", "Refresh"],
        "btn.install": ["Установить", "Install"],
        "btn.remove": ["Удалить", "Remove"],
        "btn.settings": ["Настройки", "Settings"],
        "btn.export": ["Экспорт", "Export"],
        "btn.import": ["Импорт", "Import"],
        "btn.close": ["Закрыть", "Close"],
        "btn.cancel": ["Отмена", "Cancel"],
        "tabs.installed": ["Установленные", "Installed"],
        "tabs.library": ["Библиотека", "Library"],
        "tabs.packs": ["Райс-паки", "Rice packs"],
        "audit.title": ["Аудит системы", "System audit"],
        "audit.advise": ["Только советовать", "Advise only"],
        "audit.ask": ["Спрашивать", "Ask"],
        "audit.auto": ["Автопилот", "Autopilot"],
        "audit.observed": ["Замечено", "Observed"],
        "audit.gain": ["Что улучшит", "What it improves"],
        "audit.command": ["Команда", "Command"],
        "audit.recs": ["Рекомендации", "Recommendations"],
        "audit.none": ["Рекомендаций нет — система в порядке", "No recommendations — system is fine"],
        "audit.crash": ["Найдена незавершённая игровая сессия", "Unfinished game session found"],
        "audit.recover": ["Откатить и восстановить", "Roll back and restore"],
        "audit.history": ["История откатов и действий", "History & rollbacks"],
        "audit.automation": ["Режим автоматизации", "Automation mode"],
        "audit.autopilot": ["Автопилот", "Autopilot"],
        "audit.hysteresis": ["Задержка против мигания, сек", "Anti-flicker delay, sec"],
        "audit.battery": ["Реакция на батарею", "React to battery"],
        "audit.report": ["Обезличенный отчёт", "Anonymized report"],
        "audit.running": ["работает", "running"],
        "audit.stopped": ["остановлен", "stopped"],
        "ext.disable_in_game": ["Гасить в ИГРЫ", "Disable in GAMES"],
        "ext.bad": ["проблемное", "problem"],
        "ext.compatible": ["совместимо", "compatible"],
        "ext.incompatible": ["несовместимо", "incompatible"],
        "ext.user": ["пользовательское", "user"],
        "ext.system": ["системное", "system"],
        "ext.install_zip": ["Установить из .zip", "Install from .zip"],
        "ext.commands": ["Команды", "Commands"],
        "themes.installed": ["Установленные темы", "Installed themes"],
        "themes.library": ["Библиотека тем", "Theme library"],
        "themes.revert": ["Вернуть прошлую тему", "Restore previous theme"],
        "themes.apply": ["Применить", "Apply"],
        "themes.install": ["Установить", "Install"],
        "themes.remove": ["Удалить", "Remove"],
        "themes.preinstalled": ["в системе", "in system"],
        "themes.commands": ["Команды", "Commands"],
        "themes.empty": ["Установленных тем пока нет", "No installed themes yet"],
        "packs.apply": ["Применить райс-пак", "Apply rice pack"],
        "packs.import": ["Импорт .vecore.json", "Import .vecore.json"],
        "packs.empty": ["Райс-паков пока нет", "No rice packs yet"],
        "packs.commands": ["Команды", "Commands"],
        "power.falcond": [
            "Обнаружен falcond (Nobara): VECORE не перетирает его профиль питания.",
            "falcond (Nobara) detected: VECORE will not override its power profile."
        ],
        "root.warning": [
            "Твик меняет системный параметр и запросит пароль через pkexec.",
            "This tweak changes a system parameter and asks for a password via pkexec."
        ],
        "root.confirm": ["Понятно, применить", "Understood, apply"],
        "toast.done": ["Готово", "Done"],
        "tweak.unavailable": ["Недоступно в этом окружении", "Not available in this environment"],
        "home.big_normal": ["ОБЫЧНЫЙ", "NORMAL"],
        "home.big_games": ["ИГРЫ", "GAMES"],
        "section.search": ["Результаты поиска", "Search results"]
    })

    function t(key) {
        var pair = _strings[key]
        if (!pair) return key
        return lang === "ru" ? pair[0] : pair[1]
    }
}
