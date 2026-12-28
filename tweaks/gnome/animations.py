"""GNOME: анимации интерфейса."""
from .common import GSettingsToggle


class AnimationsTweak(GSettingsToggle):
    id = "gnome.animations"
    category = "visual"
    de = ("gnome",)
    requires = ("gsettings",)
    schema = "org.gnome.desktop.interface"
    key = "enable-animations"
    title = {"ru": "Анимации интерфейса", "en": "Interface animations"}
    description = {
        "ru": "Плавные переходы окон и рабочего стола. В игровом режиме выключаются.",
        "en": "Smooth window and desktop transitions. Disabled in games mode.",
    }
    order = 10
