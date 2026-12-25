import QtQuick
import QtQuick.Shapes
import "Tones.js" as Tones

Shape {
    id: spark
    property real side: 26
    width: side; height: side
    preferredRendererType: Shape.CurveRenderer
    ShapePath {
        strokeWidth: -1
        fillGradient: LinearGradient {
            x1: 0; y1: 0; x2: spark.side; y2: spark.side
            GradientStop { position: 0; color: Tones.list[0] }
            GradientStop { position: 0.5; color: Tones.list[1] }
            GradientStop { position: 1; color: Tones.list[3] }
        }
        startX: spark.side / 2; startY: 0
        PathQuad { x: spark.side; y: spark.side / 2; controlX: spark.side * 0.58; controlY: spark.side * 0.42 }
        PathQuad { x: spark.side / 2; y: spark.side; controlX: spark.side * 0.58; controlY: spark.side * 0.58 }
        PathQuad { x: 0; y: spark.side / 2; controlX: spark.side * 0.42; controlY: spark.side * 0.58 }
        PathQuad { x: spark.side / 2; y: 0; controlX: spark.side * 0.42; controlY: spark.side * 0.42 }
    }
}
