import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import QtQuick.Dialogs

ApplicationWindow {
    id: win
    width: 1040
    height: 700
    minimumWidth: 860
    minimumHeight: 560
    visible: true
    flags: Qt.Window | Qt.FramelessWindowHint
    color: Theme.bg
    title: "VECORE"

    property var allTweaks: []
    property var allPresets: []
    property var summary: ({})
    property var auditData: ({})
    property var themeCatalogData: []
    property var installedThemesData: []
    property var packsData: []
    property var extInstalledData: []
    property var extCatalogData: []
    property var autopilot: ({})
    property string activeSection: "home"
    property string searchQuery: ""
    property string extTab: "installed"
    property string previewKey: ""
    property string previewText: ""
    property string pendingRootId: ""
    property var pendingRootValue: true

    readonly property var sections: [
        {"id": "home", "label": Theme.t("nav.home")},
        {"id": "visual", "label": Theme.t("nav.visual")},
        {"id": "extensions", "label": Theme.t("nav.extensions")},
        {"id": "themes", "label": Theme.t("nav.themes")},
        {"id": "power", "label": Theme.t("nav.power")},
        {"id": "audit", "label": Theme.t("nav.audit")}
    ]

    function reload() {
        allTweaks = bridge.tweaks()
        allPresets = bridge.presets()
        summary = bridge.statusSummary()
        auditData = bridge.audit()
        themeCatalogData = bridge.themeCatalog()
        installedThemesData = bridge.installedThemes()
        packsData = bridge.packList()
        extInstalledData = bridge.installedExtensions()
        extCatalogData = bridge.extensionCatalog()
        autopilot = bridge.autopilotInfo()
    }

    Component.onCompleted: { Theme.lang = bridge.lang; reload() }
    Connections {
        target: bridge
        function onChanged() { reload() }
        function onLanguageChanged() { Theme.lang = bridge.lang; reload() }
        function onToast(message) { toast.show(message) }
    }

    function searchActive() { return searchQuery.trim().length > 0 }

    function filteredTweaks(cats) {
        var q = searchQuery.toLowerCase().trim()
        var res = []
        for (var i = 0; i < allTweaks.length; i++) {
            var tw = allTweaks[i]
            if (cats.indexOf(tw.category) < 0)
                continue
            if (q.length > 0 && tw.title.toLowerCase().indexOf(q) < 0
                && tw.description.toLowerCase().indexOf(q) < 0
                && tw.id.toLowerCase().indexOf(q) < 0)
                continue
            res.push(tw)
        }
        return res
    }

    function searchResults() {
        var q = searchQuery.toLowerCase().trim()
        var res = []
        if (!q.length) return res
        for (var i = 0; i < allTweaks.length; i++) {
            var tw = allTweaks[i]
            if (tw.title.toLowerCase().indexOf(q) >= 0
                || tw.description.toLowerCase().indexOf(q) >= 0
                || tw.id.toLowerCase().indexOf(q) >= 0
                || tw.category.toLowerCase().indexOf(q) >= 0)
                res.push(tw)
        }
        return res
    }

    function auditFactLines() {
        var f = auditData.facts || {}
        var lines = []
        lines.push({"k": "DE / session", "v": String(f.desktop || "—") + " / " + String(f.session_type || "—")})
        lines.push({"k": "distro", "v": String(f.distro || "—")})
        lines.push({"k": Theme.t("status.power"), "v": String(f.power_backend || "—") + " / " + String(f.power_profile || "—")})
        lines.push({"k": "falcond", "v": f.falcond ? "yes" : "no"})
        lines.push({"k": "CPU", "v": String(f.cpu || "—")})
        lines.push({"k": "GPU", "v": String(f.gpu || "—")})
        lines.push({"k": "battery", "v": f.battery ? (f.on_battery ? "on battery" : "AC") : "no"})
        lines.push({"k": "extensions", "v": String(f.extensions ? f.extensions.length : 0) + " GNOME / " + String(f.kwin_scripts ? f.kwin_scripts.length : 0) + " KWin"})
        return lines
    }

    function togglePreview(key, text) {
        if (previewKey === key) {
            previewKey = ""
            previewText = ""
        } else {
            previewKey = key
            previewText = text
        }
    }

    Rectangle {
        anchors.fill: parent
        color: Theme.bg
        border.color: Theme.border
        border.width: 1
        radius: 14

        ColumnLayout {
            anchors.fill: parent
            spacing: 0

            // ===== Верхняя шапка окна =====
            Rectangle {
                Layout.fillWidth: true
                height: 46
                color: "transparent"

                DragHandler {
                    onActiveChanged: if (active) {
                        if (typeof win.startSystemMove === "function")
                            win.startSystemMove()
                    }
                }

                RowLayout {
                    anchors.fill: parent
                    anchors.leftMargin: 14
                    anchors.rightMargin: 10
                    spacing: 10
                    z: 1

                    Image {
                        source: bridge.assetUrl("vecore.svg")
                        sourceSize.width: 24
                        sourceSize.height: 24
                        Layout.preferredWidth: 24
                        Layout.preferredHeight: 24
                        fillMode: Image.PreserveAspectFit
                    }
                    Label {
                        text: Theme.t("app.title")
                        color: Theme.white
                        font.family: Theme.font
                        font.pixelSize: 15
                        font.bold: true
                        font.letterSpacing: 1.5
                    }
                    Rectangle {
                        height: 20
                        width: alphaLabel.implicitWidth + 12
                        radius: 6
                        color: Theme.accentBg
                        border.color: Theme.accent
                        border.width: 1
                        Label {
                            id: alphaLabel
                            anchors.centerIn: parent
                            text: Theme.t("app.badge")
                            color: Theme.accent
                            font.family: Theme.font
                            font.pixelSize: 10
                            font.bold: true
                        }
                    }
                    Label {
                        text: Theme.t("app.slogan")
                        color: Theme.muted
                        font.family: Theme.font
                        font.pixelSize: 11
                        elide: Text.ElideRight
                        Layout.maximumWidth: 230
                    }
                    Item { Layout.fillWidth: true }

                    Button {
                        text: Theme.t("demo.badge")
                        implicitHeight: 26
                        implicitWidth: 58
                        onClicked: bridge.setDemo(!bridge.demo)
                        background: Rectangle {
                            radius: 6
                            color: bridge.demo ? Theme.accentBg : Theme.card
                            border.color: bridge.demo ? Theme.accent : Theme.border
                        }
                        contentItem: Label {
                            text: parent.text
                            color: bridge.demo ? Theme.accent : Theme.muted
                            font.family: Theme.font
                            font.pixelSize: 10
                            font.bold: true
                            horizontalAlignment: Text.AlignHCenter
                            verticalAlignment: Text.AlignVCenter
                        }
                    }

                    Button {
                        text: "—"
                        implicitWidth: 28
                        implicitHeight: 26
                        onClicked: win.showMinimized()
                        background: Rectangle {
                            radius: 6
                            color: parent.hovered ? Theme.border : "transparent"
                        }
                        contentItem: Label {
                            text: parent.text
                            color: Theme.muted
                            font.family: Theme.font
                            font.pixelSize: 14
                            horizontalAlignment: Text.AlignHCenter
                            verticalAlignment: Text.AlignVCenter
                        }
                    }

                    Button {
                        text: "×"
                        implicitWidth: 28
                        implicitHeight: 26
                        onClicked: win.close()
                        background: Rectangle {
                            radius: 6
                            color: parent.hovered ? Theme.borderHover : "transparent"
                        }
                        contentItem: Label {
                            text: parent.text
                            color: Theme.text
                            font.family: Theme.font
                            font.pixelSize: 16
                            horizontalAlignment: Text.AlignHCenter
                            verticalAlignment: Text.AlignVCenter
                        }
                    }
                }
            }

            Rectangle { Layout.fillWidth: true; height: 1; color: Theme.border }

            RowLayout {
                Layout.fillWidth: true
                Layout.fillHeight: true
                spacing: 0

                // ===== Сайдбар =====
                Rectangle {
                    Layout.preferredWidth: 224
                    Layout.fillHeight: true
                    color: Theme.sidebar

                    ColumnLayout {
                        anchors.fill: parent
                        anchors.margins: 12
                        spacing: 8

                        TextField {
                            Layout.fillWidth: true
                            height: 36
                            placeholderText: Theme.t("search.placeholder")
                            placeholderTextColor: Theme.hint
                            color: Theme.text
                            font.family: Theme.font
                            font.pixelSize: 12
                            selectByMouse: true
                            onTextChanged: win.searchQuery = text
                            background: Rectangle {
                                radius: 8
                                color: Theme.card
                                border.color: parent.activeFocus ? Theme.accent : Theme.border
                                border.width: 1
                            }
                        }

                        Repeater {
                            model: win.sections
                            delegate: Button {
                                Layout.fillWidth: true
                                height: 36
                                // «Желе»: пункт меню пружинит при нажатии.
                                scale: down ? 0.94 : (hovered ? 1.02 : 1.0)
                                transformOrigin: Item.Center
                                Behavior on scale {
                                    SpringAnimation { spring: 4.4; damping: 0.28; epsilon: 0.005 }
                                }
                                onClicked: {
                                    win.searchQuery = ""
                                    win.activeSection = modelData.id
                                }
                                background: Rectangle {
                                    radius: 8
                                    color: (win.activeSection === modelData.id && !win.searchActive()) ? Theme.accentBg
                                           : (parent.hovered ? Theme.card : "transparent")
                                    border.color: (win.activeSection === modelData.id && !win.searchActive()) ? Theme.accent : "transparent"
                                    border.width: 1
                                    Behavior on color { ColorAnimation { duration: 110 } }
                                }
                                contentItem: Label {
                                    text: modelData.label
                                    color: (win.activeSection === modelData.id && !win.searchActive()) ? Theme.accent : Theme.text
                                    font.family: Theme.font
                                    font.pixelSize: 12
                                    verticalAlignment: Text.AlignVCenter
                                    leftPadding: 10
                                }
                            }
                        }

                        Item { Layout.fillHeight: true }

                        RowLayout {
                            Layout.fillWidth: true
                            spacing: 6
                            MButton {
                                text: "RU"
                                flatStyle: true
                                accent: bridge.lang === "ru"
                                fontSize: 9
                                height: 22
                                onClicked: bridge.setLanguage("ru")
                            }
                            MButton {
                                text: "EN"
                                flatStyle: true
                                accent: bridge.lang === "en"
                                fontSize: 9
                                height: 22
                                onClicked: bridge.setLanguage("en")
                            }
                            Item { Layout.fillWidth: true }
                            Label {
                                text: "v" + bridge.appVersion
                                color: Theme.hint
                                font.family: Theme.font
                                font.pixelSize: 9
                            }
                        }

                        Button {
                            Layout.fillWidth: true
                            height: 34
                            text: Theme.t("btn.revert_all")
                            onClicked: bridge.revertAll()
                            background: Rectangle {
                                radius: 8
                                color: parent.hovered ? Theme.cardHover : Theme.card
                                border.color: Theme.border
                                border.width: 1
                            }
                            contentItem: Label {
                                text: parent.text
                                color: Theme.text
                                font.family: Theme.font
                                font.pixelSize: 10
                                horizontalAlignment: Text.AlignHCenter
                                verticalAlignment: Text.AlignVCenter
                            }
                        }
                    }
                }

                // ===== Контент =====
                Rectangle {
                    Layout.fillWidth: true
                    Layout.fillHeight: true
                    color: Theme.bg

                    ScrollView {
                        id: scroll
                        anchors.fill: parent
                        clip: true
                        contentWidth: availableWidth
                        ScrollBar.horizontal.policy: ScrollBar.AlwaysOff

                        ColumnLayout {
                            width: parent.parent.width
                            anchors { left: parent.left; right: parent.right; top: parent.top; margins: 20 }
                            spacing: 10

                            RowLayout {
                                Layout.fillWidth: true
                                spacing: 8
                                Label {
                                    Layout.fillWidth: true
                                    text: win.searchActive() ? Theme.t("section.search") : Theme.t("nav." + win.activeSection)
                                    color: Theme.white
                                    font.family: Theme.font
                                    font.pixelSize: 20
                                    font.bold: true
                                }
                                MButton {
                                    text: Theme.t("btn.refresh")
                                    flatStyle: true
                                    fontSize: 10
                                    height: 26
                                    onClicked: bridge.notifyChanged()
                                }
                            }

                            // ===== ПОИСК =====
                            ColumnLayout {
                                visible: win.searchActive()
                                Layout.fillWidth: true
                                spacing: 8
                                Repeater {
                                    model: win.searchResults()
                                    delegate: TweakRow {
                                        Layout.fillWidth: true
                                        tweakId: modelData.id
                                        text: modelData.title
                                        description: modelData.description
                                        kind: modelData.kind
                                        checked: modelData.status === true
                                        value: modelData.status === null ? "" : String(modelData.status)
                                        options: modelData.options
                                        icon: modelData.icon
                                        needsRoot: modelData.needsRoot === true
                                        showCommands: win.previewKey === modelData.id
                                        commandsText: win.previewText
                                        onToggled: function(on) {
                                            if (modelData.needsRoot) { win.pendingRootId = modelData.id; win.pendingRootValue = on; rootDialog.open() }
                                            else bridge.setTweak(modelData.id, on)
                                        }
                                        onOptionSelected: function(name) {
                                            if (modelData.needsRoot) { win.pendingRootId = modelData.id; win.pendingRootValue = name; rootDialog.open() }
                                            else bridge.setTweak(modelData.id, name)
                                        }
                                        onActionTriggered: bridge.setTweak(modelData.id, true)
                                        onRevertRequested: bridge.revertTweak(modelData.id)
                                        onCommandsRequested: win.togglePreview(modelData.id, bridge.previewCommands(modelData.id))
                                    }
                                }
                                Label {
                                    visible: win.searchResults().length === 0
                                    text: Theme.t("tweak.unavailable")
                                    color: Theme.hint
                                    font.family: Theme.font
                                    font.pixelSize: 12
                                }
                            }

                            // ===== ОСНОВНЫЕ =====
                            ColumnLayout {
                                visible: !win.searchActive() && win.activeSection === "home"
                                Layout.fillWidth: true
                                spacing: 12

                                RowLayout {
                                    Layout.fillWidth: true
                                    spacing: 12
                                    PresetCard {
                                        Layout.fillWidth: true
                                        large: true
                                        presetId: "normal"
                                        presetName: Theme.t("home.big_normal")
                                        presetDescription: win.summary.lang === "ru"
                                            ? "ОБОИ  ·  ЭФФЕКТЫ  ·  АНИМАЦИИ"
                                            : "WALLPAPER  ·  EFFECTS  ·  ANIMATIONS"
                                        active: win.summary.presetId === "normal"
                                        onClicked: bridge.applyPreset("normal")
                                    }
                                    PresetCard {
                                        Layout.fillWidth: true
                                        large: true
                                        presetId: "games"
                                        presetName: Theme.t("home.big_games")
                                        presetDescription: win.summary.lang === "ru"
                                            ? "БЕЗ ОБОЕВ  ·  ЭФФЕКТЫ ВЫКЛ  ·  ПИТАНИЕ MAX"
                                            : "NO WALLPAPER  ·  EFFECTS OFF  ·  MAX POWER"
                                        active: win.summary.presetId === "games"
                                        onClicked: bridge.applyPreset("games")
                                    }
                                }

                                Rectangle {
                                    Layout.fillWidth: true
                                    implicitHeight: statusCol.implicitHeight + 22
                                    radius: 14
                                    color: Theme.card
                                    border.color: Theme.border
                                    border.width: 1
                                    ColumnLayout {
                                        id: statusCol
                                        anchors { left: parent.left; right: parent.right; top: parent.top; margins: 12 }
                                        spacing: 3
                                        Label {
                                            Layout.fillWidth: true
                                            horizontalAlignment: Text.AlignHCenter
                                            text: Theme.t("status.now") + ": " + (win.summary.presetLabel || "—")
                                            color: Theme.text
                                            font.family: Theme.font
                                            font.pixelSize: 13
                                            font.letterSpacing: 1
                                        }
                                        Label {
                                            Layout.fillWidth: true
                                            horizontalAlignment: Text.AlignHCenter
                                            text: Theme.t("status.power") + ": " + (win.summary.power || "—")
                                            color: Theme.muted
                                            font.family: Theme.font
                                            font.pixelSize: 10
                                            font.letterSpacing: 1
                                        }
                                        Label {
                                            Layout.fillWidth: true
                                            visible: win.summary.falcond === true
                                            horizontalAlignment: Text.AlignHCenter
                                            text: Theme.t("power.falcond")
                                            color: Theme.warn
                                            font.family: Theme.font
                                            font.pixelSize: 9
                                            wrapMode: Text.WordWrap
                                        }
                                    }
                                }
                            }

                            // ===== ВИЗУАЛ =====
                            ColumnLayout {
                                visible: !win.searchActive() && win.activeSection === "visual"
                                Layout.fillWidth: true
                                spacing: 8
                                Repeater {
                                    model: win.filteredTweaks(["visual"])
                                    delegate: TweakRow {
                                        Layout.fillWidth: true
                                        tweakId: modelData.id
                                        text: modelData.title
                                        description: modelData.description
                                        kind: modelData.kind
                                        checked: modelData.status === true
                                        value: modelData.status === null ? "" : String(modelData.status)
                                        options: modelData.options
                                        icon: modelData.icon
                                        needsRoot: modelData.needsRoot === true
                                        showCommands: win.previewKey === modelData.id
                                        commandsText: win.previewText
                                        onToggled: function(on) {
                                            if (modelData.needsRoot) { win.pendingRootId = modelData.id; win.pendingRootValue = on; rootDialog.open() }
                                            else bridge.setTweak(modelData.id, on)
                                        }
                                        onOptionSelected: function(name) {
                                            if (modelData.needsRoot) { win.pendingRootId = modelData.id; win.pendingRootValue = name; rootDialog.open() }
                                            else bridge.setTweak(modelData.id, name)
                                        }
                                        onActionTriggered: bridge.setTweak(modelData.id, true)
                                        onRevertRequested: bridge.revertTweak(modelData.id)
                                        onCommandsRequested: win.togglePreview(modelData.id, bridge.previewCommands(modelData.id))
                                    }
                                }
                                Label {
                                    visible: win.filteredTweaks(["visual"]).length === 0
                                    text: Theme.t("tweak.unavailable")
                                    color: Theme.hint
                                    font.family: Theme.font
                                    font.pixelSize: 12
                                }
                            }

                            // ===== РАСШИРЕНИЯ =====
                            ColumnLayout {
                                visible: !win.searchActive() && win.activeSection === "extensions"
                                Layout.fillWidth: true
                                spacing: 8

                                RowLayout {
                                    Layout.fillWidth: true
                                    spacing: 8
                                    MButton {
                                        text: Theme.t("tabs.installed") + " (" + win.extInstalledData.length + ")"
                                        accent: win.extTab === "installed"
                                        flatStyle: win.extTab !== "installed"
                                        fontSize: 10
                                        height: 28
                                        onClicked: win.extTab = "installed"
                                    }
                                    MButton {
                                        text: Theme.t("tabs.library") + " (" + win.extCatalogData.length + ")"
                                        accent: win.extTab === "library"
                                        flatStyle: win.extTab !== "library"
                                        fontSize: 10
                                        height: 28
                                        onClicked: win.extTab = "library"
                                    }
                                    Item { Layout.fillWidth: true }
                                    MButton {
                                        text: Theme.t("ext.install_zip")
                                        flatStyle: true
                                        fontSize: 10
                                        height: 28
                                        onClicked: zipDialog.open()
                                    }
                                }

                                Repeater {
                                    model: win.extTab === "installed" ? win.extInstalledData : []
                                    delegate: Rectangle {
                                        Layout.fillWidth: true
                                        implicitHeight: extRow.implicitHeight + 18
                                        radius: 12
                                        color: Theme.card
                                        border.color: modelData.bad ? Theme.warn : Theme.border
                                        border.width: 1
                                        RowLayout {
                                            id: extRow
                                            anchors { left: parent.left; right: parent.right; top: parent.top; margins: 11 }
                                            spacing: 9
                                            ToggleSwitch {
                                                checked: modelData.enabled === true
                                                onToggled: function(v) { bridge.toggleExtension(modelData.uuid, v) }
                                            }
                                            ColumnLayout {
                                                Layout.fillWidth: true
                                                spacing: 1
                                                Label {
                                                    Layout.fillWidth: true
                                                    text: modelData.name
                                                    color: Theme.text
                                                    font.family: Theme.font
                                                    font.pixelSize: 12
                                                    elide: Text.ElideRight
                                                }
                                                Label {
                                                    Layout.fillWidth: true
                                                    text: Theme.t(modelData.location === "user" ? "ext.user" : "ext.system")
                                                          + " · " + modelData.uuid
                                                          + (modelData.bad ? "  ! " + Theme.t("ext.bad") : "")
                                                    color: modelData.bad ? Theme.warn : Theme.hint
                                                    font.family: Theme.font
                                                    font.pixelSize: 9
                                                    elide: Text.ElideRight
                                                }
                                            }
                                            MButton {
                                                text: Theme.t("ext.disable_in_game")
                                                accent: modelData.disableInGame === true
                                                flatStyle: modelData.disableInGame !== true
                                                fontSize: 9
                                                height: 24
                                                onClicked: bridge.toggleExtensionRule(modelData.uuid)
                                            }
                                            MButton {
                                                text: Theme.t("btn.settings")
                                                flatStyle: true
                                                fontSize: 9
                                                height: 24
                                                onClicked: bridge.openExtensionPrefs(modelData.uuid)
                                            }
                                        }
                                    }
                                }

                                Repeater {
                                    model: win.extTab === "library" ? win.extCatalogData : []
                                    delegate: Rectangle {
                                        Layout.fillWidth: true
                                        implicitHeight: libRow.implicitHeight + 18
                                        radius: 12
                                        color: Theme.card
                                        border.color: Theme.border
                                        border.width: 1
                                        ColumnLayout {
                                            id: libRow
                                            anchors { left: parent.left; right: parent.right; top: parent.top; margins: 11 }
                                            spacing: 4
                                            RowLayout {
                                                Layout.fillWidth: true
                                                spacing: 8
                                                Label {
                                                    Layout.fillWidth: true
                                                    text: modelData.name
                                                    color: Theme.white
                                                    font.family: Theme.font
                                                    font.pixelSize: 12
                                                }
                                                Label {
                                                    text: (modelData.compatible ? Theme.t("ext.compatible") : Theme.t("ext.incompatible"))
                                                          + (modelData.installed ? " · " + Theme.t("themes.installed") : "")
                                                    color: modelData.compatible ? Theme.accent : Theme.warn
                                                    font.family: Theme.font
                                                    font.pixelSize: 9
                                                }
                                            }
                                            Label {
                                                Layout.fillWidth: true
                                                text: modelData.description
                                                color: Theme.muted
                                                font.family: Theme.font
                                                font.pixelSize: 10
                                                wrapMode: Text.Wrap
                                            }
                                            Label {
                                                Layout.fillWidth: true
                                                text: modelData.groupName + " · " + modelData.id + " · " + modelData.shellVersions
                                                color: Theme.hint
                                                font.family: Theme.font
                                                font.pixelSize: 9
                                                elide: Text.ElideRight
                                            }
                                            RowLayout {
                                                spacing: 8
                                                MButton {
                                                    visible: !modelData.installed
                                                    text: Theme.t("btn.install")
                                                    accent: true
                                                    fontSize: 9
                                                    height: 24
                                                    enabled: modelData.compatible
                                                    onClicked: bridge.installExtension(modelData.id)
                                                }
                                                MButton {
                                                    visible: modelData.installed && !modelData.preinstalled
                                                    text: Theme.t("btn.remove")
                                                    flatStyle: true
                                                    fontSize: 9
                                                    height: 24
                                                    onClicked: bridge.removeExtension(modelData.id)
                                                }
                                                MButton {
                                                    text: Theme.t("ext.commands")
                                                    flatStyle: true
                                                    fontSize: 9
                                                    height: 24
                                                    onClicked: win.togglePreview("ext:" + modelData.id, bridge.extensionPreview(modelData.id))
                                                }
                                                Item { Layout.fillWidth: true }
                                            }
                                            Rectangle {
                                                visible: win.previewKey === ("ext:" + modelData.id)
                                                Layout.fillWidth: true
                                                implicitHeight: visible ? extCmd.implicitHeight + 14 : 0
                                                radius: 8
                                                color: Theme.sidebar
                                                border.color: Theme.border
                                                Text {
                                                    id: extCmd
                                                    anchors { left: parent.left; right: parent.right; top: parent.top; margins: 7 }
                                                    text: win.previewText
                                                    color: Theme.muted
                                                    font.family: "Monospace"
                                                    font.pixelSize: 10
                                                    wrapMode: Text.WrapAnywhere
                                                }
                                            }
                                        }
                                    }
                                }
                            }

                            // ===== ТЕМЫ И РАЙС-ПАКИ =====
                            ColumnLayout {
                                visible: !win.searchActive() && win.activeSection === "themes"
                                Layout.fillWidth: true
                                spacing: 10

                                RowLayout {
                                    Layout.fillWidth: true
                                    Label {
                                        Layout.fillWidth: true
                                        text: Theme.t("themes.installed")
                                        color: Theme.muted
                                        font.family: Theme.font
                                        font.pixelSize: 10
                                        font.letterSpacing: 2
                                    }
                                    MButton {
                                        text: Theme.t("themes.revert")
                                        flatStyle: true
                                        fontSize: 9
                                        height: 24
                                        onClicked: bridge.revertTheme()
                                    }
                                }

                                Label {
                                    visible: win.installedThemesData.length === 0
                                    text: Theme.t("themes.empty")
                                    color: Theme.hint
                                    font.family: Theme.font
                                    font.pixelSize: 11
                                }

                                Repeater {
                                    model: win.installedThemesData
                                    delegate: Rectangle {
                                        Layout.fillWidth: true
                                        implicitHeight: instRow.implicitHeight + 16
                                        radius: 11
                                        color: Theme.card
                                        border.color: Theme.border
                                        RowLayout {
                                            id: instRow
                                            anchors { left: parent.left; right: parent.right; top: parent.top; margins: 10 }
                                            spacing: 8
                                            Label {
                                                Layout.fillWidth: true
                                                text: modelData.name
                                                color: Theme.text
                                                font.family: Theme.font
                                                font.pixelSize: 12
                                            }
                                            Label {
                                                text: modelData.type
                                                color: Theme.hint
                                                font.family: Theme.font
                                                font.pixelSize: 9
                                            }
                                            MButton {
                                                text: Theme.t("themes.apply")
                                                accent: true
                                                fontSize: 9
                                                height: 24
                                                onClicked: bridge.applyTheme(modelData.id)
                                            }
                                        }
                                    }
                                }

                                Label {
                                    text: Theme.t("themes.library")
                                    color: Theme.muted
                                    font.family: Theme.font
                                    font.pixelSize: 10
                                    font.letterSpacing: 2
                                }

                                Repeater {
                                    model: win.themeCatalogData
                                    delegate: ThemeCard {
                                        Layout.fillWidth: true
                                        themeId: modelData.id
                                        name: modelData.name
                                        typeLabel: modelData.type
                                        license: modelData.license
                                        author: modelData.author
                                        notes: modelData.notes
                                        installed: modelData.installed
                                        preinstalled: modelData.preinstalled
                                        commandsText: modelData.commandsText
                                        showCommands: win.previewKey === ("theme:" + modelData.id)
                                        onInstallRequested: bridge.installTheme(modelData.id, true)
                                        onApplyRequested: bridge.applyTheme(modelData.id)
                                        onRemoveRequested: bridge.removeTheme(modelData.id)
                                        onToggleCommands: win.togglePreview("theme:" + modelData.id, modelData.commandsText)
                                    }
                                }

                                RowLayout {
                                    Layout.fillWidth: true
                                    Label {
                                        Layout.fillWidth: true
                                        text: Theme.t("tabs.packs")
                                        color: Theme.muted
                                        font.family: Theme.font
                                        font.pixelSize: 10
                                        font.letterSpacing: 2
                                    }
                                    MButton {
                                        text: Theme.t("packs.import")
                                        flatStyle: true
                                        fontSize: 9
                                        height: 24
                                        onClicked: packDialog.open()
                                    }
                                }

                                Label {
                                    visible: win.packsData.length === 0
                                    text: Theme.t("packs.empty")
                                    color: Theme.hint
                                    font.family: Theme.font
                                    font.pixelSize: 11
                                }

                                Repeater {
                                    model: win.packsData
                                    delegate: Rectangle {
                                        Layout.fillWidth: true
                                        implicitHeight: packRow.implicitHeight + 18
                                        radius: 12
                                        color: Theme.card
                                        border.color: Theme.border
                                        border.width: 1
                                        ColumnLayout {
                                            id: packRow
                                            anchors { left: parent.left; right: parent.right; top: parent.top; margins: 11 }
                                            spacing: 4
                                            RowLayout {
                                                Layout.fillWidth: true
                                                spacing: 8
                                                Label {
                                                    Layout.fillWidth: true
                                                    text: modelData.name
                                                    color: Theme.white
                                                    font.family: Theme.font
                                                    font.pixelSize: 12
                                                }
                                                Label {
                                                    text: ".vecore.json"
                                                    color: Theme.muted
                                                    font.family: "Monospace"
                                                    font.pixelSize: 9
                                                }
                                            }
                                            Label {
                                                Layout.fillWidth: true
                                                text: modelData.description
                                                color: Theme.muted
                                                font.family: Theme.font
                                                font.pixelSize: 10
                                                wrapMode: Text.Wrap
                                            }
                                            RowLayout {
                                                spacing: 8
                                                MButton {
                                                    text: Theme.t("packs.apply")
                                                    accent: true
                                                    fontSize: 9
                                                    height: 24
                                                    onClicked: bridge.packApply(modelData.id)
                                                }
                                                MButton {
                                                    text: Theme.t("packs.commands")
                                                    flatStyle: true
                                                    fontSize: 9
                                                    height: 24
                                                    onClicked: win.togglePreview("pack:" + modelData.id, modelData.commandsText)
                                                }
                                                MButton {
                                                    visible: !modelData.builtin
                                                    text: Theme.t("btn.remove")
                                                    flatStyle: true
                                                    fontSize: 9
                                                    height: 24
                                                    onClicked: bridge.packDelete(modelData.id)
                                                }
                                                Item { Layout.fillWidth: true }
                                            }
                                            Rectangle {
                                                visible: win.previewKey === ("pack:" + modelData.id)
                                                Layout.fillWidth: true
                                                implicitHeight: visible ? packCmd.implicitHeight + 14 : 0
                                                radius: 8
                                                color: Theme.sidebar
                                                border.color: Theme.border
                                                Text {
                                                    id: packCmd
                                                    anchors { left: parent.left; right: parent.right; top: parent.top; margins: 7 }
                                                    text: win.previewText
                                                    color: Theme.muted
                                                    font.family: "Monospace"
                                                    font.pixelSize: 10
                                                    wrapMode: Text.WrapAnywhere
                                                }
                                            }
                                        }
                                    }
                                }
                            }

                            // ===== ПИТАНИЕ И ИГРЫ =====
                            ColumnLayout {
                                visible: !win.searchActive() && win.activeSection === "power"
                                Layout.fillWidth: true
                                spacing: 8

                                Rectangle {
                                    visible: win.summary.falcond === true
                                    Layout.fillWidth: true
                                    implicitHeight: falTxt.implicitHeight + 20
                                    radius: 11
                                    color: Theme.accentBg
                                    border.color: Theme.warn
                                    Text {
                                        id: falTxt
                                        anchors { left: parent.left; right: parent.right; top: parent.top; margins: 10 }
                                        text: "! " + Theme.t("power.falcond")
                                        color: Theme.warn
                                        font.family: Theme.font
                                        font.pixelSize: 10
                                        wrapMode: Text.Wrap
                                    }
                                }

                                Repeater {
                                    model: win.filteredTweaks(["power", "gaming", "audio"])
                                    delegate: TweakRow {
                                        Layout.fillWidth: true
                                        tweakId: modelData.id
                                        text: modelData.title
                                        description: modelData.description
                                        kind: modelData.kind
                                        checked: modelData.status === true
                                        value: modelData.status === null ? "" : String(modelData.status)
                                        options: modelData.options
                                        icon: modelData.icon
                                        needsRoot: modelData.needsRoot === true
                                        showCommands: win.previewKey === modelData.id
                                        commandsText: win.previewText
                                        onToggled: function(on) {
                                            if (modelData.needsRoot) { win.pendingRootId = modelData.id; win.pendingRootValue = on; rootDialog.open() }
                                            else bridge.setTweak(modelData.id, on)
                                        }
                                        onOptionSelected: function(name) {
                                            if (modelData.needsRoot) { win.pendingRootId = modelData.id; win.pendingRootValue = name; rootDialog.open() }
                                            else bridge.setTweak(modelData.id, name)
                                        }
                                        onActionTriggered: bridge.setTweak(modelData.id, true)
                                        onRevertRequested: bridge.revertTweak(modelData.id)
                                        onCommandsRequested: win.togglePreview(modelData.id, bridge.previewCommands(modelData.id))
                                    }
                                }
                            }

                            // ===== АУДИТ И АВТОПИЛОТ =====
                            ColumnLayout {
                                visible: !win.searchActive() && win.activeSection === "audit"
                                Layout.fillWidth: true
                                spacing: 10

                                Rectangle {
                                    Layout.fillWidth: true
                                    implicitHeight: factsCol.implicitHeight + 22
                                    radius: 14
                                    color: Theme.card
                                    border.color: Theme.border
                                    border.width: 1
                                    ColumnLayout {
                                        id: factsCol
                                        anchors { left: parent.left; right: parent.right; top: parent.top; margins: 12 }
                                        spacing: 5
                                        RowLayout {
                                            Layout.fillWidth: true
                                            Label {
                                                text: Theme.t("audit.title")
                                                color: Theme.white
                                                font.family: Theme.font
                                                font.pixelSize: 13
                                            }
                                            Item { Layout.fillWidth: true }
                                            Label {
                                                text: Theme.t("audit.recs") + ": " + (win.auditData.findings ? win.auditData.findings.length : 0)
                                                    + " / " + String(win.auditData.rulesTotal || 0)
                                                color: Theme.hint
                                                font.family: Theme.font
                                                font.pixelSize: 9
                                            }
                                        }
                                        GridLayout {
                                            columns: 2
                                            columnSpacing: 14
                                            rowSpacing: 2
                                            Layout.fillWidth: true
                                            Repeater {
                                                model: win.auditFactLines()
                                                delegate: RowLayout {
                                                    spacing: 8
                                                    Label {
                                                        text: modelData.k
                                                        color: Theme.muted
                                                        font.family: Theme.font
                                                        font.pixelSize: 9
                                                        Layout.preferredWidth: 110
                                                    }
                                                    Label {
                                                        Layout.fillWidth: true
                                                        text: modelData.v
                                                        color: Theme.text
                                                        font.family: Theme.font
                                                        font.pixelSize: 9
                                                        wrapMode: Text.Wrap
                                                    }
                                                }
                                            }
                                        }
                                    }
                                }

                                ColumnLayout {
                                    Layout.fillWidth: true
                                    spacing: 5
                                    Label {
                                        text: Theme.t("audit.automation")
                                        color: Theme.muted
                                        font.family: Theme.font
                                        font.pixelSize: 9
                                        font.letterSpacing: 1
                                    }
                                    RowLayout {
                                        spacing: 8
                                        Repeater {
                                            model: [
                                                {"id": "advise", "label": Theme.t("audit.advise")},
                                                {"id": "ask", "label": Theme.t("audit.ask")},
                                                {"id": "auto", "label": Theme.t("audit.auto")}
                                            ]
                                            delegate: MButton {
                                                text: modelData.label
                                                fontSize: 9
                                                height: 26
                                                accent: win.auditData.mode === modelData.id
                                                flatStyle: win.auditData.mode !== modelData.id
                                                onClicked: bridge.setAutomation(modelData.id)
                                            }
                                        }
                                        Item { Layout.fillWidth: true }
                                    }
                                }

                                Rectangle {
                                    visible: win.auditData.crash && win.auditData.crash.preset !== undefined
                                    Layout.fillWidth: true
                                    implicitHeight: crashRow.implicitHeight + 18
                                    radius: 11
                                    color: Theme.accentBg
                                    border.color: Theme.accent
                                    border.width: 1.5
                                    RowLayout {
                                        id: crashRow
                                        anchors { left: parent.left; right: parent.right; top: parent.top; margins: 10 }
                                        spacing: 10
                                        Label {
                                            Layout.fillWidth: true
                                            text: Theme.t("audit.crash") + " (" + (win.auditData.crash ? win.auditData.crash.preset : "") + ")"
                                            color: Theme.white
                                            font.family: Theme.font
                                            font.pixelSize: 10
                                            wrapMode: Text.Wrap
                                        }
                                        MButton {
                                            text: Theme.t("audit.recover")
                                            accent: true
                                            fontSize: 9
                                            height: 26
                                            onClicked: bridge.recoverCrash()
                                        }
                                    }
                                }

                                Rectangle {
                                    Layout.fillWidth: true
                                    implicitHeight: autoCol.implicitHeight + 22
                                    radius: 14
                                    color: Theme.card
                                    border.color: Theme.border
                                    border.width: 1
                                    ColumnLayout {
                                        id: autoCol
                                        anchors { left: parent.left; right: parent.right; top: parent.top; margins: 12 }
                                        spacing: 7
                                        RowLayout {
                                            Layout.fillWidth: true
                                            spacing: 8
                                            Label {
                                                text: Theme.t("audit.autopilot")
                                                color: Theme.white
                                                font.family: Theme.font
                                                font.pixelSize: 12
                                            }
                                            Label {
                                                text: win.autopilot.running ? Theme.t("audit.running") : Theme.t("audit.stopped")
                                                color: win.autopilot.running ? Theme.accent : Theme.hint
                                                font.family: Theme.font
                                                font.pixelSize: 9
                                            }
                                            Item { Layout.fillWidth: true }
                                            MButton {
                                                text: win.autopilot.running ? Theme.t("audit.stopped") : Theme.t("audit.auto")
                                                accent: !win.autopilot.running
                                                flatStyle: win.autopilot.running
                                                fontSize: 9
                                                height: 24
                                                onClicked: bridge.autopilotToggle()
                                            }
                                        }
                                        RowLayout {
                                            Layout.fillWidth: true
                                            spacing: 8
                                            Label {
                                                Layout.fillWidth: true
                                                text: Theme.t("audit.hysteresis")
                                                color: Theme.muted
                                                font.family: Theme.font
                                                font.pixelSize: 10
                                            }
                                            Repeater {
                                                model: [3, 4, 5]
                                                delegate: MButton {
                                                    text: String(modelData) + "s"
                                                    fontSize: 9
                                                    height: 24
                                                    accent: Math.round(win.autopilot.hysteresis || 4) === modelData
                                                    flatStyle: Math.round(win.autopilot.hysteresis || 4) !== modelData
                                                    onClicked: bridge.autopilotSet(modelData, win.autopilot.batteryAuto === true)
                                                }
                                            }
                                        }
                                        RowLayout {
                                            Layout.fillWidth: true
                                            spacing: 8
                                            Label {
                                                Layout.fillWidth: true
                                                text: Theme.t("audit.battery")
                                                color: Theme.muted
                                                font.family: Theme.font
                                                font.pixelSize: 10
                                            }
                                            ToggleSwitch {
                                                checked: win.autopilot.batteryAuto === true
                                                onToggled: function(v) { bridge.autopilotSet(win.autopilot.hysteresis || 4, v) }
                                            }
                                        }
                                    }
                                }

                                RowLayout {
                                    Layout.fillWidth: true
                                    spacing: 8
                                    Label {
                                        Layout.fillWidth: true
                                        text: Theme.t("audit.recs") + " (" + (win.auditData.findings ? win.auditData.findings.length : 0) + ")"
                                        color: Theme.muted
                                        font.family: Theme.font
                                        font.pixelSize: 9
                                        font.letterSpacing: 2
                                    }
                                    MButton {
                                        visible: win.auditData.findings && win.auditData.findings.length > 0
                                        text: Theme.t("btn.apply")
                                        accent: true
                                        fontSize: 9
                                        height: 24
                                        onClicked: bridge.applyRecommended()
                                    }
                                    MButton {
                                        text: Theme.t("btn.copy_report")
                                        flatStyle: true
                                        fontSize: 9
                                        height: 24
                                        onClicked: bridge.copyReport()
                                    }
                                }

                                Repeater {
                                    model: win.auditData.findings ? win.auditData.findings : []
                                    delegate: AuditCard {
                                        Layout.fillWidth: true
                                        ruleId: modelData.id
                                        severity: modelData.severity
                                        title: modelData.title
                                        observed: modelData.observed
                                        gain: modelData.gain
                                        commandsText: modelData.commandsText
                                        showCommands: win.previewKey === ("audit:" + modelData.id)
                                        onApplyRequested: bridge.applyRecommendation(modelData.id)
                                        onToggleCommands: win.togglePreview("audit:" + modelData.id, modelData.commandsText)
                                    }
                                }

                                Label {
                                    visible: !win.auditData.findings || win.auditData.findings.length === 0
                                    text: Theme.t("audit.none")
                                    color: Theme.hint
                                    font.family: Theme.font
                                    font.pixelSize: 11
                                }

                                Label {
                                    visible: win.auditData.history && win.auditData.history.length > 0
                                    text: Theme.t("audit.history")
                                    color: Theme.muted
                                    font.family: Theme.font
                                    font.pixelSize: 9
                                    font.letterSpacing: 2
                                }

                                Repeater {
                                    model: win.auditData.history ? win.auditData.history : []
                                    delegate: Rectangle {
                                        Layout.fillWidth: true
                                        implicitHeight: histTxt.implicitHeight + 14
                                        radius: 9
                                        color: Theme.sidebar
                                        border.color: Theme.border
                                        Text {
                                            id: histTxt
                                            anchors { left: parent.left; right: parent.right; top: parent.top; margins: 8 }
                                            text: modelData.tweak + " · " + modelData.action
                                                  + (modelData.ok ? " · ok" : " · ERR")
                                                  + (modelData.command ? "\n" + modelData.command : "")
                                            color: modelData.ok ? Theme.muted : Theme.warn
                                            font.family: "Monospace"
                                            font.pixelSize: 9
                                            wrapMode: Text.WrapAnywhere
                                        }
                                    }
                                }
                            }
                        }
                    }
                }
            }
        }

        // ===== Тост =====
        Rectangle {
            id: toast
            property string text: ""
            visible: opacity > 0
            opacity: 0
            width: toastTxt.implicitWidth + 28
            height: 34
            radius: 10
            color: Theme.accentBg
            border.color: Theme.accent
            anchors { horizontalCenter: parent.horizontalCenter; bottom: parent.bottom; bottomMargin: 18 }
            z: 50
            Text {
                id: toastTxt
                anchors.centerIn: parent
                text: toast.text
                color: Theme.white
                font.family: Theme.font
                font.pixelSize: 10
            }
            Timer { id: toastTimer; interval: 2200; onTriggered: toast.opacity = 0 }
            function show(msg) {
                if (!msg) return
                text = msg
                opacity = 1
                toastTimer.restart()
            }
            Behavior on opacity { NumberAnimation { duration: 160 } }
        }
    }

    // ===== Диалоги =====
    FileDialog {
        id: zipDialog
        title: Theme.t("ext.install_zip")
        nameFilters: ["Zip archives (*.zip)"]
        fileMode: FileDialog.OpenFile
        onAccepted: bridge.installExtensionZip(selectedFile.toString())
    }

    FileDialog {
        id: packDialog
        title: Theme.t("packs.import")
        nameFilters: ["VECORE rice packs (*.vecore.json)", "JSON (*.json)"]
        fileMode: FileDialog.OpenFile
        onAccepted: bridge.packImport(selectedFile.toString())
    }

    Dialog {
        id: rootDialog
        title: Theme.t("root.warning")
        anchors.centerIn: parent
        modal: true
        width: 420
        ColumnLayout {
            anchors.fill: parent
            spacing: 10
            Label {
                Layout.fillWidth: true
                text: Theme.t("root.warning")
                color: Theme.text
                font.family: Theme.font
                font.pixelSize: 11
                wrapMode: Text.WordWrap
            }
            Label {
                text: win.pendingRootId
                color: Theme.accent
                font.family: "Monospace"
                font.pixelSize: 10
            }
            RowLayout {
                Layout.fillWidth: true
                spacing: 8
                Item { Layout.fillWidth: true }
                MButton {
                    text: Theme.t("btn.cancel")
                    flatStyle: true
                    fontSize: 10
                    onClicked: rootDialog.close()
                }
                MButton {
                    text: Theme.t("root.confirm")
                    accent: true
                    fontSize: 10
                    onClicked: {
                        bridge.setTweakRoot(win.pendingRootId, win.pendingRootValue)
                        rootDialog.close()
                    }
                }
            }
        }
    }
}
