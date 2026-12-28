#!/usr/bin/env python3
"""Переключатель режимов системы: Обычный / Игры (GTK4, шрифт Marvin)."""
import os
import subprocess

import gi
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk, Gio, Gdk, GLib

APP_ID = "local.modeswitch"
SCRIPT = os.path.expanduser("~/.local/bin/switch-mode")
MARVIN_URL = "file:///home/bobrkurva/.local/share/fonts/m/Marvin.ttf"

CSS = """
@font-face {
  font-family: "Marvin";
  src: url("%(marvin)s");
}

window, .root { background-color: #0e1014; }
window { border-radius: 18px; }

.brand { font-family: "Marvin"; font-size: 30px; color: #ffffff; letter-spacing: 2px; }
.brand-sub { font-family: "Marvin"; font-size: 12px; color: #7d8797; letter-spacing: 3px; }

.card {
  padding: 24px 22px;
  border-radius: 22px;
  background-color: #171a21;
  border: 2px solid #232833;
  font-family: "Marvin";
}
.card:hover { background-color: #1d222c; border-color: #2f3644; }

.card-title { font-family: "Marvin"; font-size: 34px; color: #e9edf5; letter-spacing: 1px; }
.card-desc { font-family: "Marvin"; font-size: 12px; color: #7d8797; letter-spacing: 1px; }

.card-active-normal { background-color: #1a2b48; border-color: #5aa7ff; }
.card-active-normal .card-title { color: #ffffff; }
.card-active-games { background-color: #14382b; border-color: #3ddc97; }
.card-active-games .card-title { color: #ffffff; }

.status-box { padding: 16px 4px 2px 4px; }
.status-main { font-family: "Marvin"; font-size: 16px; color: #c3cbd9; letter-spacing: 1px; }
.status-hint { font-family: "Marvin"; font-size: 11px; color: #5e6777; letter-spacing: 1px; }
""" % {"marvin": MARVIN_URL}


def enabled_exts():
    return list(Gio.Settings.new("org.gnome.shell").get_strv("enabled-extensions"))


def current_mode():
    return "normal" if any("hanabi" in e for e in enabled_exts()) else "games"


def power_profile():
    try:
        return subprocess.check_output(["powerprofilesctl", "get"], text=True).strip()
    except Exception:
        return "?"


class ModeWindow(Gtk.ApplicationWindow):
    def __init__(self, app):
        super().__init__(application=app, title="Режим системы")
        self.set_default_size(500, 590)
        self.set_resizable(False)

        provider = Gtk.CssProvider()
        provider.load_from_data(CSS, len(CSS))
        Gtk.StyleContext.add_provider_for_display(
            Gdk.Display.get_default(), provider, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION
        )

        main = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=14)
        main.set_margin_top(26)
        main.set_margin_bottom(20)
        main.set_margin_start(24)
        main.set_margin_end(24)

        brand = Gtk.Label(label="РЕЖИМ СИСТЕМЫ")
        brand.add_css_class("brand")
        brand.set_halign(Gtk.Align.START)
        sub = Gtk.Label(label="ВЫБЕРИ, КАК ЖИТЬ КОМПУ")
        sub.add_css_class("brand-sub")
        sub.set_halign(Gtk.Align.START)
        main.append(brand)
        main.append(sub)

        self.btn_normal = self._make_card(
            "ОБЫЧНЫЙ", "ОБОИ  ·  ЭФФЕКТЫ  ·  АНИМАЦИИ", "normal"
        )
        self.btn_games = self._make_card(
            "ИГРЫ", "БЕЗ ОБОЕВ  ·  ЭФФЕКТЫ ВЫКЛ  ·  ПИТАНИЕ MAX", "games"
        )
        main.append(self.btn_normal)
        main.append(self.btn_games)

        self.status = Gtk.Label()
        self.status.add_css_class("status-main")
        self.status.set_halign(Gtk.Align.CENTER)
        self.hint = Gtk.Label()
        self.hint.add_css_class("status-hint")
        self.hint.set_halign(Gtk.Align.CENTER)

        sbox = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        sbox.add_css_class("status-box")
        sbox.append(self.status)
        sbox.append(self.hint)
        main.append(sbox)

        self.set_child(main)
        self._refresh()

    def _make_card(self, title, desc, mode):
        btn = Gtk.Button()
        btn.add_css_class("card")

        inner = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        t = Gtk.Label(label=title)
        t.add_css_class("card-title")
        t.set_halign(Gtk.Align.START)
        d = Gtk.Label(label=desc)
        d.add_css_class("card-desc")
        d.set_halign(Gtk.Align.START)
        inner.append(t)
        inner.append(d)

        btn.set_child(inner)
        btn.connect("clicked", self._on_click, mode)
        return btn

    def _on_click(self, _btn, mode):
        subprocess.run([SCRIPT, mode], check=False, capture_output=True)
        GLib.timeout_add(250, self._refresh)

    def _refresh(self):
        cur = current_mode()
        for mode, btn in (("normal", self.btn_normal), ("games", self.btn_games)):
            for cls in ("card-active-normal", "card-active-games"):
                btn.remove_css_class(cls)
        if cur == "normal":
            self.btn_normal.add_css_class("card-active-normal")
            self.status.set_label("СЕЙЧАС: ОБЫЧНЫЙ РЕЖИМ")
        else:
            self.btn_games.add_css_class("card-active-games")
            self.status.set_label("СЕЙЧАС: ИГРОВОЙ РЕЖИМ")
        self.hint.set_label("ПИТАНИЕ: " + power_profile().upper())
        return False


class ModeApp(Gtk.Application):
    def __init__(self):
        super().__init__(application_id=APP_ID)

    def do_activate(self):
        win = self.props.active_window
        if not win:
            win = ModeWindow(self)
        win.present()


if __name__ == "__main__":
    app = ModeApp()
    app.run(None)
