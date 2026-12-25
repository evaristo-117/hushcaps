import QtQuick
import QtQuick.Shapes
import "Tones.js" as Tones

// A pill filled with the four colours going round
Shape {
    id: ring
    property real turn: 0
    ShapePath {
        strokeWidth: -1
        fillGradient: ConicalGradient {
            centerX: ring.width / 2; centerY: ring.height / 2; angle: ring.turn
            GradientStop { position: 0; color: Tones.list[0] }
            GradientStop { position: 0.25; color: Tones.list[1] }
            GradientStop { position: 0.5; color: Tones.list[3] }
            GradientStop { position: 0.75; color: Tones.list[2] }
            GradientStop { position: 1; color: Tones.list[0] }
        }
        PathRectangle { width: ring.width; height: ring.height; radius: ring.height / 2 }
    }
}
