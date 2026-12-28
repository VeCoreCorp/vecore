import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

Rectangle {
    id: root
    property string tweakId: ""
    property string text: ""
    property string description: ""
    property string kind: "toggle"
    property bool checked: false
    property string value: ""
    property var options: []
    property string icon: "•"
    property bool needsRoot: false
    property bool showCommands: false
    property string commandsText: ""

    signal toggled(bool on)
    signal optionSelected(string name)
    signal actionTriggered()
    signal revertRequested()
    signal commandsRequested()

    width: parent ? parent.width : 0
    implicitHeight: content.implicitHeight + 26
    radius: 14
    border.width: 1
    color: hover.hovered ? Theme.cardHover : Theme.card
    border.color: hover.hovered ? Theme.borderHover : Theme.border
    Behavior on color { ColorAnimation { duration: 110 } }
    Behavior on border.color { ColorAnimation { duration: 110 } }

    // «Желе»: карточка едва приподнимается на hover, иконка пружинит.
    scale: hover.hovered ? 1.006 : 1.0
    transformOrigin: Item.Center
    Behavior on scale {
        SpringAnimation { spring: 3.8; damping: 0.32; epsilon: 0.003 }
    }

    HoverHandler { id: hover }

    ColumnLayout {
        id: content
        anchors { left: parent.left; right: parent.right; top: parent.top; margins: 14 }
        spacing: 8

        RowLayout {
            Layout.fillWidth: true
            spacing: 12

            Rectangle {
                Layout.preferredWidth: 34
                Layout.preferredHeight: 34
                Layout.alignment: Qt.AlignTop
                radius: 9
                color: Theme.sidebar
                border.color: hover.hovered ? Theme.accent : Theme.border
                Behavior on border.color { ColorAnimation { duration: 110 } }
                scale: hover.hovered ? 1.1 : 1.0
                Behavior on scale {
                    SpringAnimation { spring: 4.6; damping: 0.28; epsilon: 0.005 }
                }
                Text {
                    anchors.centerIn: parent
                    text: root.icon
                    color: Theme.accent
                    font.family: Theme.font
                    font.pixelSize: 16
                    rotation: hover.hovered ? -6 : 0
                    Behavior on rotation {
                        SpringAnimation { spring: 4.0; damping: 0.25; epsilon: 0.05 }
                    }
                }
            }

            ColumnLayout {
                Layout.fillWidth: true
                spacing: 2
                Text {
                    Layout.fillWidth: true
                    text: root.text
                    color: Theme.text
                    font.family: Theme.font
                    font.pixelSize: 14
                    wrapMode: Text.WordWrap
                }
                Text {
                    Layout.fillWidth: true
                    visible: text.length > 0
                    text: root.description
                    color: Theme.muted
                    font.family: Theme.font
                    font.pixelSize: 11
                    wrapMode: Text.WordWrap
                }
                Text {
                    Layout.fillWidth: true
                    visible: root.needsRoot
                    text: "! pkexec — " + Theme.t("root.warning")
                    color: Theme.warn
                    font.family: Theme.font
                    font.pixelSize: 10
                    wrapMode: Text.WordWrap
                }
            }

            Loader {
                Layout.alignment: Qt.AlignVCenter
                sourceComponent: root.kind === "choice" ? choiceComp
                                : root.kind === "action" ? actionComp : toggleComp
            }

            Rectangle {
                width: 30
                height: 30
                radius: 8
                color: cmdHover.hovered || root.showCommands ? Theme.accentBg : Theme.sidebar
                border.color: root.showCommands ? Theme.accent : Theme.border
                scale: cmdPress.pressed ? 0.88 : (cmdHover.hovered ? 1.08 : 1.0)
                Behavior on scale {
                    SpringAnimation { spring: 4.8; damping: 0.28; epsilon: 0.005 }
                }
                Text {
                    anchors.centerIn: parent
                    text: ">_"
                    color: root.showCommands ? Theme.accent : Theme.muted
                    font.family: "Monospace"
                    font.pixelSize: 11
                }
                HoverHandler { id: cmdHover }
                MouseArea {
                    id: cmdPress
                    anchors.fill: parent
                    cursorShape: Qt.PointingHandCursor
                    onClicked: root.commandsRequested()
                }
            }
        }

        RowLayout {
            Layout.fillWidth: true
            spacing: 8
            MButton {
                text: Theme.t("btn.revert")
                flatStyle: true
                fontSize: 10
                height: 24
                onClicked: root.revertRequested()
            }
            Item { Layout.fillWidth: true }
        }

        Rectangle {
            visible: opacity > 0
            opacity: root.showCommands ? 1 : 0
            Layout.fillWidth: true
            implicitHeight: root.showCommands ? cmdText.implicitHeight + 18 : 0
            radius: 9
            color: Theme.sidebar
            border.color: Theme.border
            Behavior on opacity { NumberAnimation { duration: 140; easing.type: Easing.OutBack } }
            Text {
                id: cmdText
                anchors { left: parent.left; right: parent.right; top: parent.top; margins: 9 }
                text: root.commandsText.length ? root.commandsText : "(no changes)"
                color: Theme.muted
                font.family: "Monospace"
                font.pixelSize: 11
                wrapMode: Text.WrapAnywhere
            }
        }
    }

    Component {
        id: toggleComp
        ToggleSwitch {
            checked: root.checked
            onToggled: function(v) { root.toggled(v) }
        }
    }

    Component {
        id: actionComp
        MButton {
            text: Theme.t("btn.apply")
            accent: true
            fontSize: 11
            height: 28
            onClicked: root.actionTriggered()
        }
    }

    Component {
        id: choiceComp
        ComboBox {
            id: combo
            implicitWidth: 170
            implicitHeight: 32
            model: root.options
            currentIndex: Math.max(0, root.options.indexOf(root.value))
            font.family: Theme.font
            font.pixelSize: 11
            onActivated: function(index) { root.optionSelected(root.options[index]) }

            background: Rectangle {
                radius: 8
                color: combo.hovered ? Theme.cardHover : Theme.sidebar
                border.color: combo.activeFocus || combo.popup.visible ? Theme.accent : Theme.border
                border.width: 1
            }

            contentItem: Text {
                leftPadding: 12
                rightPadding: 26
                text: combo.displayText
                color: Theme.text
                font: combo.font
                verticalAlignment: Text.AlignVCenter
                elide: Text.ElideRight
            }

            indicator: Text {
                anchors.right: parent.right
                anchors.rightMargin: 10
                anchors.verticalCenter: parent.verticalCenter
                text: "▾"
                color: combo.popup.visible ? Theme.accent : Theme.muted
                font.pixelSize: 11
            }

            delegate: ItemDelegate {
                id: item
                width: combo.popup.width
                height: 30
                highlighted: combo.highlightedIndex === index
                contentItem: Text {
                    text: modelData
                    color: item.highlighted ? Theme.accent : Theme.text
                    font.family: Theme.font
                    font.pixelSize: 11
                    verticalAlignment: Text.AlignVCenter
                }
                background: Rectangle {
                    color: item.highlighted ? Theme.cardHover : "transparent"
                }
            }

            popup: Popup {
                y: combo.height + 4
                width: combo.width
                implicitHeight: list.contentHeight + 8
                padding: 4
                contentItem: ListView {
                    id: list
                    clip: true
                    implicitHeight: contentHeight
                    model: combo.popup.visible ? combo.delegateModel : null
                    currentIndex: combo.highlightedIndex
                    ScrollIndicator.vertical: ScrollIndicator { }
                }
                background: Rectangle {
                    radius: 8
                    color: Theme.card
                    border.color: Theme.accent
                    border.width: 1
                }
            }
        }
    }
}
