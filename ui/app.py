"""Запуск GUI VECORE: PySide6 + QML (Basic), нативный Wayland (wayland;xcb)."""
from __future__ import annotations

import os
import signal
import sys
from pathlib import Path

from PySide6.QtCore import QTimer, QUrl
from PySide6.QtGui import QFontDatabase, QGuiApplication, QIcon
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtQuickControls2 import QQuickStyle
from PySide6.QtWidgets import QMenu, QSystemTrayIcon

REPO_ROOT = Path(__file__).resolve().parents[1]


def _install_signals(app: QGuiApplication) -> None:
    signal.signal(signal.SIGINT, lambda *_: app.quit())
    signal.signal(signal.SIGTERM, lambda *_: app.quit())
    timer = QTimer()
    timer.setInterval(250)
    timer.timeout.connect(lambda: None)
    timer.start()
    app._vecore_timer = timer  # type: ignore[attr-defined]


def main(lang: str | None = None, demo: bool = False) -> int:
    if not os.environ.get("QT_QPA_PLATFORM"):
        os.environ["QT_QPA_PLATFORM"] = "wayland;xcb"
    QQuickStyle.setStyle("Basic")
    app = QGuiApplication(sys.argv[:1])
    app.setApplicationName("VECORE")
    app.setApplicationDisplayName("VECORE")
    app.setOrganizationName("vecore")
    app.setDesktopFileName("local.vecore")

    font = REPO_ROOT / "assets" / "Marvin.ttf"
    if font.exists():
        QFontDatabase.addApplicationFont(str(font))
    icon_path = REPO_ROOT / "assets" / "vecore.svg"
    if icon_path.exists():
        app.setWindowIcon(QIcon(str(icon_path)))

    from .bridge import Bridge

    bridge = Bridge(lang=lang, demo=demo)
    _install_signals(app)

    engine = QQmlApplicationEngine()
    ctx = engine.rootContext()
    ctx.setContextProperty("bridge", bridge)
    qml = REPO_ROOT / "ui" / "qml" / "Main.qml"
    engine.load(QUrl.fromLocalFile(str(qml)))
    if not engine.rootObjects():
        sys.stderr.write("VECORE QML failed to load\n")
        return 1

    if QSystemTrayIcon.isSystemTrayAvailable():
        win = engine.rootObjects()[0]
        tray = QSystemTrayIcon(QIcon(str(icon_path)) if icon_path.exists() else app.windowIcon(), app)
        tray.setToolTip("VECORE")
        menu = QMenu()

        def _show() -> None:
            win.setProperty("visible", True)
            win.show()
            win.raise_()

        menu.addAction("Open VECORE").triggered.connect(_show)
        menu.addAction("Normal").triggered.connect(lambda: bridge.applyPreset("normal"))
        menu.addAction("Games").triggered.connect(lambda: bridge.applyPreset("games"))
        menu.addSeparator()
        menu.addAction("Quit").triggered.connect(app.quit)
        tray.setContextMenu(menu)
        tray.activated.connect(lambda reason: _show() if int(reason) == QSystemTrayIcon.Trigger else None)
        tray.show()
        app._vecore_tray = tray  # type: ignore[attr-defined]

    return app.exec()
