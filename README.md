# VECORE 1.0 — `v0.1.0-alpha`

**RU:** Твикер режимов рабочего стола в тёмно-зелёной палитре. Слоган: **«Выбери, как жить компу»**.
**EN:** Dark-green desktop mode tweaker. Slogan: **“Pick how your rig runs”**.

VECORE переключает пресеты «ОБЫЧНЫЙ / ИГРЫ», даёт локальный детерминированный аудит (`rules/*.json`), автопилот с гистерезисом, безопасные библиотеки тем и расширений, райс-паки `*.vecore.json`, снимки `snapshots.json` и полный откат. Только user-space, без `sudo`.

![VECORE](docs/screenshots/home.png)

## Возможности

- **Пресеты и режимы.** «ОБЫЧНЫЙ» и «ИГРЫ» — крупные карточки как в прототипе. Свои пресеты и райс-паки `*.vecore.json`.
- **Модульные твики.** 1 файл = 1 твик в `tweaks/{gnome,kde,audio,games}/`: `id`, `category`, `de` (`gnome`/`kde`/`any`), проверка утилит через `shutil.which`, методы `status()`, `apply(value)`, `revert(backup_value)`, `preview_commands(value)`.
- **Адаптеры DE и питания.** GNOME: `gsettings`, `gnome-extensions` (полный UUID, поочерёдно с проверкой статуса и откатом). KDE Plasma 6: `kwriteconfig6`, `qdbus6 org.kde.KWin /KWin reconfigure`, `kpackagetool6`. Питание: автовыбор `powerprofilesctl` → `tuned-adm` → `tlp`. Если активен `falcond` (Nobara), VECORE **не** перетирает профиль питания и честно показывает это в UI и аудите.
- **Расширения.** Вкладки «Установленные» (офлайн, `user`/`system`, вкл/выкл, `prefs`, флаг `disable_in_game` в `extensions_rules.json`) и «Библиотека» (`catalog/extensions.json`, проверка `shell-version` и `sha256`, установка из `.zip` с защитой от zip-slip).
- **Темы и райс-паки.** `catalog/themes.json` + `catalog/packs.json`, установка строго в `~/.local/share/{themes,icons,color-schemes,plasma}`, проверка `sha256`, защита от path traversal. Фирменная тема VECORE и цветовая схема.
- **Аудит и самолечение.** `rules/*.json` (что замечено → что улучшит → точная команда → откат), режимы «Только советовать / Спрашивать / Автопилот». Флаг активной игровой сессии `active-game-session.json` — после падения/выключения VECORE предлагает чистый откат. `SIGINT`/`SIGTERM` обрабатываются.
- **Автопилот.** Реакция на Steam/игры/полноэкранные окна и на батарею, гистерезис 3–5 секунд против мигания при Alt+Tab.
- **Dry-run и прозрачность.** У каждой строки настройки — иконка `>_` с точными командами; у тем и расширений — предпросмотр команд.
- **RU + EN.** EN по умолчанию для систем без русской локали.
- **Демо-режим для скриншотов/видео:** `vecore --demo` прячет имя пользователя, `/home/...`, хост и локальные PCI-ID.

## Установка и запуск

```bash
git clone https://github.com/godgul123123-bit/vecore.git ~/Projects/vecore
cd ~/Projects/vecore
./install.sh                 # в ~/.local, без sudo; создаёт команду `vecore` и .desktop

# или прямо из папки проекта:
QT_QPA_PLATFORM="wayland;xcb" python3 vecore.py
QT_QPA_PLATFORM="wayland;xcb" python3 vecore.py --demo
```

Требования: Python 3.10+, PySide6 (Qt 6 QML, стиль `Basic`), `gsettings`, `gnome-extensions` (GNOME), `kwriteconfig6`/`qreadconfig6`/`kpackagetool6`/`qdbus6` (KDE), `powerprofilesctl`/`tuned-adm`/`tlp`, `wpctl`. Системные жесты `pkexec` — только для явно помеченных твиков.

## CLI

```bash
vecore                        # открыть GUI
vecore --demo                 # GUI в демо-режиме (чистые скриншоты)
vecore preset games           # применить пресет (normal, games)
vecore preset games --dry-run # показать точные команды
vecore revert --all           # вернуть всё как было (snapshots.json)
vecore revert gnome.animations
vecore audit                  # локальный аудит и рекомендации
vecore audit --apply-recommended --dry-run
vecore audit --mode advise|ask|auto
vecore audit --recover        # откатить незавершённую игровую сессию
vecore report [file]          # обезличенный отчёт для GitHub Issue
vecore list [category]
vecore status
vecore theme list|install ID|apply ID|revert|remove ID
vecore ext list|catalog|install ID|remove UUID|install-zip FILE|flag UUID|toggle UUID on|off
vecore pack list|apply ID|import FILE.vecore.json|export ID FILE|delete ID
vecore autopilot [--once]
```

`--lang en|ru`, `--dry-run`, `--allow-root`, `--demo` работают до и после подкоманды.
EN по умолчанию, если локаль не русская.

## Структура

```
vecore.py                    точка входа CLI/GUI
core/
  snapshots.py               snapshots.json, история, active-game-session.json, режимы
  auditor.py                 правила, рекомендации, обезличенный отчёт
  autopilot.py               игры/Steam/полноэкранные окна, батарея, гистерезис
  installer.py               безопасные архивы (sha256, zip-slip), темы, расширения, паки
  engine.py presets.py facts.py rules.py env.py runner.py paths.py i18n.py
tweaks/
  base.py registry.py        API твиков, автопоиск
  gnome/ kde/ audio/ games/  1 файл = 1 твик (по одному настройке)
ui/
  app.py bridge.py           PySide6 QML (Basic), Wayland (wayland;xcb), трей
  qml/                       Theme.qml, Main.qml, TweakRow, PresetCard, ThemeCard, AuditCard
rules/*.json                 база знаний: условие, команда, откат, RU/EN
catalog/                     themes.json, extensions.json, packs.json
assets/                      vecore.svg, Marvin.ttf, themes/*.zip, extensions/*.zip
packs/*.vecore.json          райс-паки
packaging/vecore.spec        RPM spec (Fedora COPR / Nobara)
docs/index.html              сайт GitHub Pages + пресс-кит
README.md, ROADMAP.md, LICENSE (GPL-3.0)
prototype/                   неизменённая копия исходного прототипа
```

## Формат `*.vecore.json` (райс-пак)

```json
{
  "format": "vecore-pack/v1",
  "id": "my-pack",
  "name": {"ru": "Мой стиль", "en": "My style"},
  "description": {"ru": "…", "en": "…"},
  "tweaks": {"gnome.animations": true, "games.dnd": false},
  "themes": {"install_apply": ["vecore-brand", "vecore-brand-color"]},
  "extensions": {"blur-my-shell@aunetx": false},
  "session_flag": false
}
```

Импорт: `vecore pack import фал.vecore.json` или кнопка «Импорт .vecore.json» в разделе «Темы». Файл попадает в `~/.config/vecore/packs/`.

## Свой твик (1 файл = 1 твик)

```python
# tweaks/gnome/my_tweak.py
from tweaks.gnome.common import GSettingsToggle

class MyTweak(GSettingsToggle):
    id = "gnome.my_tweak"
    category = "visual"
    de = ("gnome",)
    requires = ("gsettings",)
    schema = "org.gnome.desktop.interface"
    key = "enable-hot-corners"
    title = {"ru": "Моя настройка", "en": "My tweak"}
    description = {"ru": "Короткое пояснение.", "en": "Short explanation."}
```

Базовый класс даёт `status()`, `apply(value)`, `revert(backup_value)`, `preview_commands(value)` и снимки в `snapshots.json` до первой правки.

## Упаковка (Fedora COPR / Nobara)

```bash
# из корня проекта
tar czf ~/rpmbuild/SOURCES/vecore-0.1.0.tar.gz --transform 's,^\.,vecore-0.1.0,' .
rpmbuild -ba packaging/vecore.spec
```

Спека ставит `/usr/bin/vecore`, `/usr/share/vecore` и `.desktop`. Для COPR достаточно положить спеку и Source0 в репозиторий.

## Безопасность

- Никаких захардкоженных личных путей: только `Path.home()` и `XDG_CONFIG_HOME`.
- Конфигурация: `$XDG_CONFIG_HOME/vecore/` (`snapshots.json`, `active-game-session.json`, `extensions_rules.json`, `packs/`, `rules/`).
- Установка архивов: проверка `sha256`, запрет `..`/абсолютных путей и симлинков; скачивание без `sha256` отключено.
- `pkexec`-твики требуют отдельного подтверждения или `--allow-root`.
- Перед первым изменением параметра сохраняется исходное значение; кнопка «Вернуть всё как было» и `vecore revert --all` восстанавливают его.

## Ручной откат

```bash
gsettings set org.gnome.desktop.interface enable-animations true
gsettings set org.gnome.desktop.notifications show-banners true
gsettings reset org.gnome.shell enabled-extensions
gsettings reset org.gnome.shell disabled-extensions
gsettings reset org.gnome.desktop.interface gtk-theme
gsettings reset org.gnome.desktop.interface color-scheme
powerprofilesctl set balanced
rm -f ~/.config/environment.d/60-vecore-proton.conf
rm -rf ~/.config/vecore
```

## Лицензия

GPL-3.0 — полный текст в `LICENSE`. Дорожная карта — в `ROADMAP.md`. Сайт и пресс-кит — в `docs/index.html`.
