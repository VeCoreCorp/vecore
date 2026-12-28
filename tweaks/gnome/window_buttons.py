"""GNOME: расположение кнопок окна."""
from .common import GSettingsChoice


class WindowButtonsTweak(GSettingsChoice):
    id = "gnome.window_buttons"
    category = "visual"
    de = ("gnome",)
    requires = ("gsettings",)
    schema = "org.gnome.desktop.wm.preferences"
    key = "button-layout"
    title = {"ru": "Кнопки окна", "en": "Window buttons"}
    description = {
        "ru": "Где показывать кнопки свернуть/развернуть/закрыть.",
        "en": "Where to show minimize/maximize/close buttons.",
    }
    options = ["right", "left"]
    values = {"right": "appmenu:minimize,maximize,close", "left": "close,minimize,maximize:"}
    order = 16
