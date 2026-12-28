import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

Rectangle {
    id: root
    property string themeId: ""
    property string name: ""
    property string typeLabel: ""
    property string license: ""
    property string author: ""
    property string notes: ""
    property bool installed: false
    property bool preinstalled: false
    property string commandsText: ""
    property bool showCommands: false
    signal installRequested()
    signal applyRequested()
    signal removeRequested()
    signal toggleCommands()

    width: parent ? parent.width : 0
    implicitHeight: body.implicitHeight + 26
    radius: 14
    border.width: 1
    color: hover.hovered ? Theme.cardHover : Theme.card
    border.color: hover.hovered ? Theme.borderHover : Theme.border
    Behavior on color { ColorAnimation { duration: 110 } }
    Behavior on border.color { ColorAnimation { duration: 110 } }

    // «Желе»: лёгкий пружинный подъём карточки на hover.
    scale: hover.hovered ? 1.006 : 1.0
    transformOrigin: Item.Center
    Behavior on scale {
        SpringAnimation { spring: 3.8; damping: 0.32; epsilon: 0.003 }
    }

    HoverHandler { id: hover }

    ColumnLayout {
        id: body
        anchors { left: parent.left; right: parent.right; top: parent.top; margins: 14 }
        spacing: 7

        RowLayout {
            Layout.fillWidth: true
            spacing: 8
            Text {
                Layout.fillWidth: true
                text: root.name
                color: Theme.white
                font.family: Theme.font
                font.pixelSize: 14
                wrapMode: Text.WordWrap
            }
            Rectangle {
                implicitWidth: badge.implicitWidth + 12
                implicitHeight: 20
                radius: 6
                color: root.installed ? Theme.accentBg : Theme.sidebar
                border.color: root.installed ? Theme.accent : Theme.border
                scale: hover.hovered ? 1.08 : 1.0
                Behavior on scale {
                    SpringAnimation { spring: 4.6; damping: 0.28; epsilon: 0.005 }
                }
                Text {
                    id: badge
                    anchors.centerIn: parent
                    text: root.installed
                          ? (root.preinstalled ? Theme.t("themes.preinstalled") : Theme.t("themes.installed"))
                          : root.typeLabel
                    color: root.installed ? Theme.accent : Theme.muted
                    font.family: Theme.font
                    font.pixelSize: 9
                }
            }
        }
        Text {
            Layout.fillWidth: true
            visible: text.length > 0
            text: root.notes
            color: Theme.muted
            font.family: Theme.font
            font.pixelSize: 11
            wrapMode: Text.WordWrap
        }
        Text {
            text: root.typeLabel + " · " + root.license + " · " + root.author
            color: Theme.hint
            font.family: Theme.font
            font.pixelSize: 9
        }
        RowLayout {
            Layout.fillWidth: true
            spacing: 8
            MButton {
                visible: !root.installed && !root.preinstalled
                text: Theme.t("themes.install")
                accent: true
                fontSize: 10
                height: 26
                onClicked: root.installRequested()
            }
            MButton {
                visible: root.installed || root.preinstalled
                text: Theme.t("themes.apply")
                accent: true
                fontSize: 10
                height: 26
                onClicked: root.applyRequested()
            }
            MButton {
                visible: root.installed && !root.preinstalled
                text: Theme.t("themes.remove")
                flatStyle: true
                fontSize: 10
                height: 26
                onClicked: root.removeRequested()
            }
            MButton {
                text: Theme.t("themes.commands")
                flatStyle: true
                fontSize: 10
                height: 26
                onClicked: root.toggleCommands()
            }
            Item { Layout.fillWidth: true }
        }
        Rectangle {
            visible: opacity > 0
            opacity: root.showCommands ? 1 : 0
            Layout.fillWidth: true
            implicitHeight: root.showCommands ? cmd.implicitHeight + 18 : 0
            radius: 9
            color: Theme.sidebar
            border.color: Theme.border
            Behavior on opacity { NumberAnimation { duration: 140; easing.type: Easing.OutBack } }
            Text {
                id: cmd
                anchors { left: parent.left; right: parent.right; top: parent.top; margins: 9 }
                text: root.commandsText.length ? root.commandsText : "(no changes)"
                color: Theme.muted
                font.family: "Monospace"
                font.pixelSize: 11
                wrapMode: Text.WrapAnywhere
            }
        }
    }
}
