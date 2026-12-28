"""GNOME: активные углы экрана."""
from .common import GSettingsToggle


class HotCornersTweak(GSettingsToggle):
    id = "gnome.hot_corners"
    category = "visual"
    de = ("gnome",)
    requires = ("gsettings",)
    schema = "org.gnome.desktop.interface"
    key = "enable-hot-corners"
    title = {"ru": "Активные углы", "en": "Hot corners"}
    description = {
        "ru": "Обзор окон при наведении в левый верхний угол.",
        "en": "Activities overview when hovering the top-left corner.",
    }
    order = 18
