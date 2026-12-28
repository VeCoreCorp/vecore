"""GNOME: поведение окон — тайлинг краями экрана."""
from .common import GSettingsToggle


class EdgeTilingTweak(GSettingsToggle):
    id = "gnome.edge_tiling"
    category = "visual"
    de = ("gnome",)
    requires = ("gsettings",)
    schema = "org.gnome.mutter"
    key = "edge-tiling"
    title = {"ru": "Тайлинг краями экрана", "en": "Edge tiling"}
    description = {
        "ru": "Притягивать окна к половине экрана перетаскиванием к краю.",
        "en": "Snap windows to half the screen by dragging to the edge.",
    }
    order = 15
