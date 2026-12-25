import QtQuick

// A pill lit only around one point of its width
Rectangle {
    id: spot
    property real at: 0.5
    property real reach: 0.2
    property color tint: "white"
    readonly property color none: Qt.rgba(tint.r, tint.g, tint.b, 0)
    radius: height / 2
    gradient: Gradient {
        orientation: Gradient.Horizontal
        GradientStop { position: Math.max(0, spot.at - spot.reach); color: spot.none }
        GradientStop { position: spot.at; color: spot.tint }
        GradientStop { position: Math.min(1, spot.at + spot.reach); color: spot.none }
    }
}
