import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

Rectangle {
    id: root
    property string ruleId: ""
    property string severity: "info"
    property string title: ""
    property string observed: ""
    property string gain: ""
    property string commandsText: ""
    property bool showCommands: false
    signal applyRequested()
    signal toggleCommands()

    width: parent ? parent.width : 0
    implicitHeight: body.implicitHeight + 26
    radius: 14
    color: hover.hovered ? Theme.cardHover : Theme.card
    border.color: root.severity === "warning" ? Theme.accent : (hover.hovered ? Theme.borderHover : Theme.border)
    border.width: root.severity === "info" ? 1 : 1.5
    Behavior on color { ColorAnimation { duration: 110 } }
    Behavior on border.color { ColorAnimation { duration: 110 } }

    // «Желе»: карточка пружинит при наведении.
    scale: hover.hovered ? 1.006 : 1.0
    transformOrigin: Item.Center
    Behavior on scale {
        SpringAnimation { spring: 3.8; damping: 0.32; epsilon: 0.003 }
    }

    HoverHandler { id: hover }

    ColumnLayout {
        id: body
        anchors { left: parent.left; right: parent.right; top: parent.top; margins: 14 }
        spacing: 6

        RowLayout {
            Layout.fillWidth: true
            spacing: 8
            Rectangle {
                implicitWidth: sev.implicitWidth + 12
                implicitHeight: 20
                radius: 6
                color: root.severity === "warning" ? Theme.accentBg : Theme.sidebar
                border.color: root.severity === "warning" ? Theme.accent : Theme.border
                scale: hover.hovered ? 1.08 : 1.0
                Behavior on scale {
                    SpringAnimation { spring: 4.6; damping: 0.28; epsilon: 0.005 }
                }
                Text {
                    id: sev
                    anchors.centerIn: parent
                    text: root.severity.toUpperCase()
                    color: root.severity === "warning" ? Theme.accent : Theme.muted
                    font.family: Theme.font
                    font.pixelSize: 9
                }
            }
            Text {
                Layout.fillWidth: true
                text: root.title
                color: Theme.white
                font.family: Theme.font
                font.pixelSize: 14
                wrapMode: Text.WordWrap
            }
            MButton {
                text: Theme.t("btn.apply")
                accent: true
                fontSize: 10
                height: 26
                onClicked: root.applyRequested()
            }
        }
        Text {
            Layout.fillWidth: true
            text: Theme.t("audit.observed") + ": " + root.observed
            color: Theme.text
            font.family: Theme.font
            font.pixelSize: 11
            wrapMode: Text.WordWrap
        }
        Text {
            Layout.fillWidth: true
            text: Theme.t("audit.gain") + ": " + root.gain
            color: Theme.muted
            font.family: Theme.font
            font.pixelSize: 11
            wrapMode: Text.WordWrap
        }
        RowLayout {
            Layout.fillWidth: true
            spacing: 8
            MButton {
                text: Theme.t("btn.show_commands")
                flatStyle: true
                fontSize: 10
                height: 24
                onClicked: root.toggleCommands()
            }
            Item { Layout.fillWidth: true }
            Text {
                text: root.ruleId
                color: Theme.hint
                font.family: Theme.font
                font.pixelSize: 9
            }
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
