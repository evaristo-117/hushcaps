// One line of a song, that fills up as it is sung. Part of Stage.qml.
import QtQuick
import QtQuick.Effects

Item {
    id: line
    property var words: []              // [[second, word]]
    property real until: 0
    property bool whole: false          // only the time of the line is known
    property bool singing: false
    property real t: 0
    property string family
    property int px: 40
    property int weight: Font.Bold
    property real room: 1000            // the widest it can be
    property real align: 0              // 0 left, 0.5 centre, 1 right
    property color ink: "white"
    property color lit: "white"         // what has been sung
    property color tint: "white"        // of the light of `glow` and of `wave`
    property real dim: 0.36             // what has not been sung yet
    property bool outline: false
    property bool glow: false
    property bool wave: false
    property bool still: false          // no animations

    readonly property real gap: px * 0.27
    // Where each word goes. Two rows of a similar length read better than a full
    // one with a word left alone below
    readonly property var plan: {
        const sizes = [];
        let total = 0, tall = 0;
        for (let i = 0; i < all.count; i++) {
            const o = all.itemAt(i);
            sizes.push(o ? o.width : 0); total += (o ? o.width : 0) + line.gap; tall = Math.max(tall, o ? o.height : 0);
        }
        total -= line.gap;
        const split = most => {
            const rows = [[]];
            let x = 0;
            sizes.forEach((w, i) => {
                if (x > 0 && x + w > most + 0.5) { rows.push([]); x = 0; }
                rows[rows.length - 1].push({ i: i, x: x }); x += w + line.gap;
            });
            return rows;
        };
        let rows = split(line.room);
        // The narrowest that does not need another row
        for (let most = total / rows.length, tries = 0; rows.length > 1 && most < line.room && tries < 30; most *= 1.04, tries++) {
            const r = split(most);
            if (r.length === rows.length) { rows = r; break; }
        }
        const spots = [];
        let widest = 0;
        const long = rows.map(r => r.length ? r[r.length - 1].x + sizes[r[r.length - 1].i] : 0);
        for (const w of long) widest = Math.max(widest, w);
        rows.forEach((r, n) => { for (const s of r) spots[s.i] = { x: s.x + (widest - long[n]) * line.align, y: n * tall }; });
        return { spots: spots, width: widest, height: rows.length * tall };
    }
    implicitWidth: plan.width
    implicitHeight: plan.height

    layer.enabled: line.glow && line.singing
    layer.effect: MultiEffect { shadowEnabled: true; shadowColor: line.tint; shadowBlur: 1; blurMax: 48; shadowHorizontalOffset: 0; shadowVerticalOffset: 0 }

    Repeater {
        id: all
        model: line.words
        Item {
            id: word
            required property var modelData
            required property int index
            readonly property real from: modelData[0]
            readonly property real end: index + 1 < line.words.length ? Math.min(line.words[index + 1][0], from + 1.6) : Math.max(Math.min(line.until, from + 2.5), from + 0.15)
            // How much of it has been sung
            readonly property real part: !line.singing ? 0 : line.whole ? 1 : Math.max(0, Math.min(1, (line.t - from) / Math.max(0.05, end - from)))
            // Up and down around its moment, for `wave`
            readonly property real lift: {
                if (!line.wave || !line.singing || line.whole) return 0;
                const p = (line.t - from + 0.18) / (Math.min(end - from, 0.9) + 0.6);
                return p <= 0 || p >= 1 ? 0 : Math.pow(Math.sin(Math.PI * p), 2);
            }
            readonly property var spot: line.plan.spots[index] ?? { x: 0, y: 0 }
            x: spot.x; y: spot.y - lift * line.px * 0.2
            width: under.implicitWidth; height: under.implicitHeight
            Text {
                id: under
                text: word.modelData[1]
                textFormat: Text.PlainText
                color: line.ink
                opacity: line.singing ? line.dim : 1
                Behavior on opacity { enabled: !line.still; NumberAnimation { duration: 300 } }
                font { family: line.family; pixelSize: line.px; weight: line.weight }
                style: line.outline ? Text.Outline : Text.Normal
                styleColor: "#d0000000"
            }
            Item {
                visible: word.part > 0
                clip: true
                // The accents and the tails of some letters go beyond their box
                width: word.part >= 1 ? parent.width + line.gap : parent.width * word.part
                height: parent.height
                Text {
                    text: under.text; textFormat: Text.PlainText; font: under.font
                    color: word.lift > 0 ? Qt.tint(line.lit, Qt.rgba(line.tint.r, line.tint.g, line.tint.b, word.lift * 0.9)) : line.lit
                    style: under.style; styleColor: under.styleColor
                }
            }
        }
    }
}
