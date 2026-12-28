"""GNOME: скорость анимаций (если ключ animation-speed поддерживается)."""
from core.runner import run
from .common import GSettingsChoice


class AnimationSpeedTweak(GSettingsChoice):
    id = "gnome.animation_speed"
    category = "visual"
    de = ("gnome",)
    requires = ("gsettings",)
    schema = "org.gnome.desktop.interface"
    key = "animation-speed"
    title = {"ru": "Скорость анимаций", "en": "Animation speed"}
    description = {
        "ru": "Обычная или быстрая скорость переходов (если ключ есть в GNOME).",
        "en": "Normal or fast transitions (if this GNOME supports animation-speed).",
    }
    options = ["normal", "fast"]
    values = {"normal": "1.0", "fast": "0.5"}
    order = 20

    @classmethod
    def supported(cls) -> bool:
        res = run(["gsettings", "list-keys", "org.gnome.desktop.interface"])
        return res.ok and "animation-speed" in res.stdout
