"""KDE Plasma 6: размытие и прозрачность окон."""
from .common import KdeTweak


class KdeBlurTweak(KdeTweak):
    id = "kde.blur"
    category = "visual"
    de = ("kde",)
    requires = ("kwriteconfig6",)
    title = {"ru": "Размытие окон KDE", "en": "KDE window blur"}
    description = {
        "ru": "Эффект blur за панелями и окнами. В играх отключается для FPS.",
        "en": "Blur behind panels and windows. Disabled in games mode for FPS.",
    }
    order = 90
    key = "blurEnabled"
