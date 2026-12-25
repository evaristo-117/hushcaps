import QtQuick
import "Tones.js" as Tones

// One line, lighting up word by word
Row {
    id: row
    required property var owner
    property var texts: []
    property var times: []
    property int px: 30
    property bool live: false       // being said
    property bool said: false       // already said: all lit
    property real dark: 0.38        // how bright a word is before its time
    property bool rises: false
    property bool tinted: false     // born with colour, then white
    property real limit: 1e6        // the widest it can be
    readonly property real fit: Math.min(1, limit / Math.max(1, width))
    signal reached(real x)          // the middle of the word being said

    spacing: Math.round(px * 0.27)
    scale: fit
    Repeater {
        model: row.texts
        Text {
            id: word
            required property string modelData
            required property int index
            readonly property bool on: row.said || (row.live && row.owner.t >= (row.times[index] ?? 0) - 0.08)
            function tell() { if (on && row.live) row.reached((x + width / 2) * row.fit); }
            onOnChanged: tell()
            onXChanged: tell()
            Component.onCompleted: tell()
            text: modelData
            textFormat: Text.PlainText
            color: on || !row.tinted ? "#ffffff" : Tones.at(index / Math.max(1, row.texts.length - 1))
            font { family: row.owner.family; pixelSize: row.px; weight: Font.Bold }
            opacity: on ? 1 : row.dark
            Behavior on opacity { NumberAnimation { duration: 240; easing.type: Easing.OutCubic } }
            Behavior on color {
                enabled: row.tinted
                SequentialAnimation {
                    PauseAnimation { duration: 180 }
                    ColorAnimation { duration: 900; easing.type: Easing.InOutSine }
                }
            }
            transform: Translate {
                y: row.rises && !word.on ? 7 : 0
                Behavior on y { NumberAnimation { duration: 320; easing.type: Easing.OutCubic } }
            }
        }
    }
}
