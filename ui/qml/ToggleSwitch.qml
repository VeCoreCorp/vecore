import QtQuick

Item {
    id: root
    property bool checked: false
    signal toggled(bool value)
    width: 46
    height: 26

    Rectangle {
        anchors.fill: parent
        radius: 13
        color: root.checked ? Theme.accentBg : Theme.border
        border.color: root.checked ? Theme.accent : Theme.borderHover
        border.width: 1.5
        Behavior on color { ColorAnimation { duration: 140 } }
        Behavior on border.color { ColorAnimation { duration: 140 } }

        Rectangle {
            id: knob
            x: root.checked ? parent.width - width - 4 : 4
            y: 4
            width: 16
            height: 16
            radius: 8
            color: root.checked ? Theme.accent : Theme.muted
            Behavior on color { ColorAnimation { duration: 140 } }
            // «Желе»: шарик с пружиной доезжает до края и слегка пружинит от нажатия.
            Behavior on x {
                SpringAnimation { spring: 4.5; damping: 0.32; epsilon: 0.005 }
            }
            scale: area.pressed ? 1.18 : 1.0
            Behavior on scale {
                SpringAnimation { spring: 5.0; damping: 0.28; epsilon: 0.005 }
            }
        }
    }
    MouseArea {
        id: area
        anchors.fill: parent
        cursorShape: Qt.PointingHandCursor
        onClicked: root.toggled(!root.checked)
    }
}
