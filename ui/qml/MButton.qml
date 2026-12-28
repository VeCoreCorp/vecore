import QtQuick
import QtQuick.Controls

Button {
    id: control
    property bool accent: false
    property bool flatStyle: false
    property bool danger: false
    property real fontSize: 12

    font.family: Theme.font
    font.pixelSize: fontSize
    height: 32
    leftPadding: 14
    rightPadding: 14

    // «Желе»: сжимается под пальцем и пружинит обратно.
    scale: control.down ? 0.92 : (control.enabled && control.hovered ? 1.035 : 1.0)
    transformOrigin: Item.Center
    Behavior on scale {
        SpringAnimation { spring: 4.2; damping: 0.28; epsilon: 0.005 }
    }

    contentItem: Text {
        text: control.text
        font: control.font
        color: control.enabled
               ? (control.accent
                  ? (control.flatStyle && !control.hovered ? Theme.accent : Theme.bg)
                  : Theme.text)
               : Theme.hint
        horizontalAlignment: Text.AlignHCenter
        verticalAlignment: Text.AlignVCenter
        elide: Text.ElideRight
        maximumLineCount: 1
    }
    background: Rectangle {
        radius: 9
        color: control.flatStyle && !control.hovered ? "transparent"
              : control.danger ? Theme.borderHover
              : control.accent ? Theme.accent
              : control.hovered ? Theme.cardHover : Theme.card
        border.color: control.accent ? Theme.accent
                    : control.danger ? Theme.warn
                    : control.flatStyle ? "transparent" : Theme.border
        border.width: 1
        Behavior on color { ColorAnimation { duration: 90 } }
    }
}
