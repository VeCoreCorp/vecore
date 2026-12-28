"""Звук: системные звуки событий GNOME."""
from tweaks.gnome.common import GSettingsToggle


class SoundEventsTweak(GSettingsToggle):
    id = "gnome.sound_events"
    category = "audio"
    de = ("gnome",)
    requires = ("gsettings",)
    schema = "org.gnome.desktop.sound"
    key = "event-sounds"
    title = {"ru": "Звуки уведомлений", "en": "Notification sounds"}
    description = {
        "ru": "Системные звуки событий (можно выключить для тихой работы).",
        "en": "System event sounds (turn off for silent work).",
    }
    order = 71
