import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

Rectangle {
    id: root
    property string presetId: ""
    property string presetName: ""
    property string presetDescription: ""
    property bool active: false
    property bool large: false
    signal clicked()

    width: parent ? parent.width : 0
    implicitHeight: large ? (body.implicitHeight + 40) : (body.implicitHeight + 24)
    radius: large ? 22 : 14
    border.width: active ? 2 : 1
    color: active ? Theme.accentBg : (hover.hovered ? Theme.cardHover : Theme.card)
    border.color: active ? Theme.accent : (hover.hovered ? Theme.borderHover : Theme.border)
    Behavior on color { ColorAnimation { duration: 120 } }
    Behavior on border.color { ColorAnimation { duration: 120 } }

    // «Желе»: карточка приподнимается на hover и пружинит при нажатии.
    scale: press.pressed ? 0.965 : (hover.hovered ? 1.012 : 1.0)
    transformOrigin: Item.Center
    Behavior on scale {
        SpringAnimation { spring: 4.0; damping: 0.3; epsilon: 0.005 }
    }

    HoverHandler { id: hover }

    ColumnLayout {
        id: body
        anchors {
            left: parent.left
            right: parent.right
            top: parent.top
            margins: large ? 22 : 14
        }
        spacing: large ? 8 : 4

        Text {
            Layout.fillWidth: true
            text: root.presetName
            color: Theme.white
            font.family: Theme.font
            font.pixelSize: root.large ? 34 : 15
            font.bold: true
            font.letterSpacing: large ? 1.5 : 0.5
            elide: Text.ElideRight
        }
        Text {
            Layout.fillWidth: true
            text: root.presetDescription
            color: root.active ? Theme.text : Theme.muted
            font.family: Theme.font
            font.pixelSize: root.large ? 12 : 10
            wrapMode: Text.WordWrap
            maximumLineCount: large ? 3 : 2
            elide: Text.ElideRight
        }
    }

    MouseArea {
        id: press
        anchors.fill: parent
        cursorShape: Qt.PointingHandCursor
        onClicked: root.clicked()
    }
}
