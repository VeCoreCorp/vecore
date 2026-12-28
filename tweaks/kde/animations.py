"""KDE Plasma 6: анимации окон."""
from .common import KdeTweak


class KdeAnimationsTweak(KdeTweak):
    id = "kde.animations"
    category = "visual"
    de = ("kde",)
    requires = ("kwriteconfig6",)
    title = {"ru": "Анимации KDE", "en": "KDE animations"}
    description = {
        "ru": "Общий эффект анимации окон Plasma + перезагрузка KWin через qdbus.",
        "en": "Plasma window animation effect + KWin reconfigure via qdbus.",
    }
    order = 80
    key = "slide-effect"
