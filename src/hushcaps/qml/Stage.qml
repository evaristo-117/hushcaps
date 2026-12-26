// The whole song, for the full screen. Plain Qt Quick, like Captions.qml: give
// it the `song` and `at` events of `hushcaps --json --lyrics` through song() and
// place(). It has no words of its own: `hint` and `empty` come from outside.
//
// `look` is one of `looks`:
//   list     the song goes up, line by line
//   cover    the cover on the left and the song on the right
//   single   one line, large, and the next one below
//   word     one word at a time, as large as it fits
//   classic  two lines at the bottom that take turns, as in a karaoke bar
//   neon     lit with the colour of the cover
//   wave     each word rises when its moment comes
//   paper    ink on paper
import QtQuick
import QtQuick.Effects

Item {
    id: stage

    property string family: "sans-serif"
    property real size: 1
    property url art: ""                // the cover
    property string hint: ""            // shown for a while, on hinted()
    property string empty: ""           // when there is no song
    property bool open: true
    property color accent: "#8ab4ff"    // of the cover, for the looks that use it
    property string serif: "serif"
    readonly property var looks: ["list", "cover", "single", "word", "classic", "neon", "wave", "paper"]
    property string look: "list"
    property string shown: "list"       // the one being drawn: it changes while nothing is seen
    onLookChanged: if (stage.some && stage.visible) swap.restart(); else { swap.stop(); scene.opacity = 1; stage.wear(stage.look); }
    function wear(look) { stage.leap(); stage.shown = look; Qt.callLater(stage.tick); }
    SequentialAnimation {
        id: swap
        NumberAnimation { target: scene; property: "opacity"; to: 0; duration: 170; easing.type: Easing.OutCubic }
        ScriptAction { script: stage.wear(stage.look) }
        PauseAnimation { duration: 60 }
        NumberAnimation { target: scene; property: "opacity"; to: 1; duration: 320; easing.type: Easing.OutCubic }
    }
    readonly property bool paper: shown === "paper"
    readonly property bool listed: shown !== "word" && shown !== "classic"
    readonly property bool centred: shown === "single" || shown === "neon" || shown === "wave"
    readonly property color ink: paper ? "#2a2521" : "white"
    // The colour of the cover, light enough to be read; a grey one stays grey
    readonly property color bright: Qt.hsla(Math.max(0, accent.hslHue), accent.hslSaturation < 0.12 ? 0 : Math.max(0.6, accent.hslSaturation), 0.72, 1)
    // The other voice, where both are in the same place
    readonly property color other: Qt.hsla((bright.hslHue + 0.5) % 1, bright.hslSaturation * 0.8, 0.8, 1)

    property string title: ""
    property string artist: ""
    property var rows: []               // the lines, and the rests between them
    property var lines: []              // only the lines
    property int cur: -1                // the row being sung, or the last one that was
    property real t: 0                  // seconds of the song
    property real at: 0
    property real since: Date.now()
    property bool running: false
    readonly property bool some: rows.length > 0
    readonly property int px: Math.round(Math.min(height * 0.054, width * 0.036) * size)
    readonly property var curve: [0.4, 0, 0.12, 1, 1, 1]
    readonly property real restful: 5   // seconds without voice that deserve the dots

    // Some songs only come with the time of each line. The looks that are made of
    // words share it out among them, by their length; the others light the line whole
    readonly property bool guessing: shown === "word" || shown === "wave" || shown === "classic"
    function shared(l) {
        const letters = l.words.map(w => w[1].length + 1.5);
        const all = letters.reduce((a, b) => a + b, 0), from = l.words[0][0];
        const lasts = Math.min((l.until - from) * 0.92, all * 0.13);
        let sum = 0;
        return l.words.map((w, i) => { const at = from + lasts * sum / all; sum += letters[i]; return [at, w[1]]; });
    }

    // {title, artist, lines: [{words: [[second, word]], until, side, back, whole}]} or null
    function song(e) {
        const list = [];
        let end = 0, n = 0;
        for (const l of e ? e.lines : []) {
            const from = l.words[0][0];
            if (from - end >= stage.restful) list.push({ rest: true, n: n, from: end + (list.length ? 0.6 : 0), until: from - 0.2 });
            list.push({ rest: false, n: n++, from: from, until: l.until, words: l.whole ? stage.shared(l) : l.words, side: l.side || 0, back: l.back || "", whole: !!l.whole });
            end = Math.max(end, l.until);
        }
        stage.cur = -1;
        stage.title = e ? e.title : "";
        stage.artist = e ? e.artist : "";
        stage.rows = list;
        stage.lines = list.filter(l => !l.rest);
        stage.leap();
        stage.tick();
    }
    function place(at, running) {
        const before = stage.t;
        stage.at = at; stage.since = Date.now(); stage.running = running;
        if (Math.abs(at - before) > 2) stage.leap();
        stage.tick();
    }
    // To its place at once, without going through the whole song. The heights of the
    // lines are only known a couple of frames later
    function leap() { sheet.jump = true; landing.restart(); }
    Timer { id: landing; interval: 90; onTriggered: sheet.jump = false }
    function tick() {
        stage.t = stage.at + (stage.running ? (Date.now() - stage.since) / 1000 : 0);
        // It moves a little before the voice: the eye has to get there first
        const now = stage.t + 0.25, l = stage.rows;
        let i = stage.cur;
        if (i >= l.length || (i >= 0 && l[i].from > now)) i = -1;
        while (i + 1 < l.length && l[i + 1].from <= now) i++;
        if (i !== stage.cur) stage.cur = i;
    }
    readonly property var row: rows[cur] ?? null
    readonly property bool resting: !!row && row.rest
    readonly property int turn: row ? row.n : 0         // the line being sung, or the next one in a rest
    function hinted() { if (stage.hint) note.show(stage.hint); }
    function say(text) { note.show(text); }

    FrameAnimation { running: stage.open && stage.visible && stage.running && stage.some; onTriggered: stage.tick() }

    clip: true
    // ── Behind: the cover, out of focus and dark ──
    Rectangle { anchors.fill: parent; color: stage.paper ? "#f0e9dc" : "#0b0b10"; Behavior on color { ColorAnimation { duration: 420 } } }
    Image {
        id: cover
        anchors.fill: parent
        source: stage.art
        // Small: it is going to be blurred, and this way it costs nothing
        sourceSize: Qt.size(96, 96)
        fillMode: Image.PreserveAspectCrop
        asynchronous: true
        visible: false
    }
    MultiEffect {
        // Larger than the screen: the blur darkens its own edges
        anchors { fill: parent; margins: -stage.width * 0.08 }
        source: cover
        autoPaddingEnabled: false
        blurEnabled: true; blur: 1; blurMax: 64; blurMultiplier: 1.5
        saturation: 0.25
        opacity: cover.status !== Image.Ready || stage.paper ? 0 : stage.shown === "neon" ? 0.45 : 1
        Behavior on opacity { NumberAnimation { duration: 700 } }
    }
    Rectangle {
        anchors.fill: parent
        color: "black"
        opacity: stage.paper ? 0 : stage.shown === "neon" ? 0.72 : stage.shown === "classic" ? 0.4 : 0.62
        Behavior on opacity { NumberAnimation { duration: 420 } }
    }

    // Three dots that fill up until the voice comes in
    component Dots: Row {
        id: dots
        property var rest: null         // the row
        property bool now: false
        property real t: 0
        property int px: 40
        property color ink: "white"
        opacity: now ? 1 : 0
        visible: opacity > 0
        Behavior on opacity { NumberAnimation { duration: 260 } }
        spacing: px * 0.36
        Repeater {
            model: dots.rest ? 3 : 0
            Rectangle {
                required property int index
                readonly property real part: !dots.now || !dots.rest ? 0 : Math.max(0, Math.min(1,
                    3 * (dots.t - dots.rest.from) / Math.max(0.1, dots.rest.until - dots.rest.from) - index))
                width: dots.px * 0.34; height: width; radius: width / 2
                color: dots.ink; opacity: 0.25 + 0.75 * part; scale: 0.85 + 0.15 * part
            }
        }
    }
    component Sung: StageLine {
        property var line: null
        words: line ? line.words : []
        until: line ? line.until : 0
        whole: !!line && line.whole && !stage.guessing
        t: singing ? stage.t : 0
        family: stage.family
        px: stage.px
        still: sheet.jump
    }

    Item {
        id: scene
        anchors.fill: parent

        // ── The words ──
        Item {
            id: sheet
            anchors { fill: parent; topMargin: stage.height * 0.07; bottomMargin: stage.height * 0.15 }
            clip: true
            visible: stage.listed
            property bool jump: true
            Column {
                id: column
                width: stage.shown === "cover" ? stage.width * 0.46 : Math.min(stage.width * 0.78, stage.px * 26)
                x: stage.shown === "cover" ? stage.width * 0.46 : (parent.width - width) / 2
                // `count` too: itemAt() does not say when the items are made again
                readonly property Item here: stage.cur >= 0 && stage.cur < all.count ? all.itemAt(stage.cur) : null
                // From the heights the rows are going to have, not from those of now: a
                // rest that opens or closes would move the target in every frame
                readonly property real before: {
                    let sum = 0;
                    for (let i = 0; i < stage.cur && i < all.count; i++) { const o = all.itemAt(i); if (o) sum += o.full; }
                    return sum;
                }
                y: sheet.height * 0.4 - (here ? before + here.full / 2 : 0)
                Behavior on y { enabled: !sheet.jump; NumberAnimation { duration: 620; easing.type: Easing.BezierSpline; easing.bezierCurve: stage.curve } }
                Repeater {
                    id: all
                    model: stage.listed ? stage.rows : []
                    Item {
                        id: row
                        required property var modelData
                        required property int index
                        readonly property int d: index - stage.cur
                        readonly property bool now: d === 0
                        readonly property bool singing: now && !modelData.rest
                        width: column.width
                        // A rest only takes up room while it lasts
                        readonly property real full: modelData.rest ? (now ? stage.px * 1.9 : 0) : body.implicitHeight + stage.px * (stage.centred ? 0.8 : 0.62)
                        height: full
                        // As the column moves, so that together they are one movement
                        Behavior on height { enabled: row.modelData.rest && !sheet.jump; NumberAnimation { duration: 620; easing.type: Easing.BezierSpline; easing.bezierCurve: stage.curve } }
                        opacity: now ? 1 : stage.shown === "single" ? (d === 1 ? 0.42 : 0)
                            : stage.shown === "neon" ? (d < 0 ? 0.16 : Math.max(0.1, 0.36 - 0.08 * d))
                            : d < 0 ? 0.26 : Math.max(0.16, 0.5 - 0.08 * d)
                        Behavior on opacity { enabled: !sheet.jump; NumberAnimation { duration: 420; easing.type: Easing.OutCubic } }
                        // Gone before the edge cuts them
                        readonly property real above: y + column.y
                        readonly property real edge: Math.max(0, Math.min(1, above / (sheet.height * 0.12), (sheet.height - above - height) / (sheet.height * 0.12)))
                        // Never `visible: false` for the far ones: the column would close
                        // their gap and everything would jump. With no opacity they cost nothing

                        Dots {
                            rest: row.modelData.rest ? row.modelData : null
                            now: row.now && row.modelData.rest
                            t: now ? stage.t : 0; px: stage.px; ink: stage.ink
                            anchors.verticalCenter: parent.verticalCenter
                            x: stage.centred ? (parent.width - width) / 2 : 0
                        }

                        Column {
                            id: body
                            visible: !row.modelData.rest
                            opacity: row.now ? 1 : row.edge
                            width: parent.width
                            spacing: stage.px * 0.12
                            readonly property real align: stage.centred ? 0.5 : row.modelData.side ? 1 : 0
                            scale: row.now ? 1 : stage.shown === "single" ? 0.5 : 0.94
                            transformOrigin: stage.shown === "single" ? Item.Top : stage.centred ? Item.Center : row.modelData.side ? Item.Right : Item.Left
                            Behavior on scale { enabled: !sheet.jump; NumberAnimation { duration: 460; easing.type: Easing.BezierSpline; easing.bezierCurve: stage.curve } }
                            Sung {
                                line: row.modelData.rest ? null : row.modelData
                                singing: row.singing
                                room: parent.width * (body.align === 1 ? 0.86 : 1)
                                align: body.align
                                x: (parent.width - width) * align
                                width: implicitWidth; height: implicitHeight
                                px: stage.shown === "single" ? stage.px * 1.5 : stage.shown === "paper" ? stage.px * 1.05 : stage.px
                                family: stage.paper ? stage.serif : stage.family
                                weight: stage.paper ? Font.Medium : Font.Bold
                                ink: stage.ink
                                lit: stage.centred && row.modelData.side ? stage.other : stage.shown === "neon" ? Qt.tint("white", Qt.rgba(stage.bright.r, stage.bright.g, stage.bright.b, 0.45)) : stage.ink
                                tint: row.modelData.side ? stage.other : stage.bright
                                dim: stage.paper ? 0.3 : 0.36
                                glow: stage.shown === "neon"
                                wave: stage.shown === "wave"
                            }
                            Text {
                                visible: !!row.modelData.back
                                width: parent.width
                                text: row.modelData.back || ""
                                textFormat: Text.PlainText
                                wrapMode: Text.WordWrap
                                horizontalAlignment: stage.centred ? Text.AlignHCenter : row.modelData.side ? Text.AlignRight : Text.AlignLeft
                                color: stage.ink; opacity: 0.6
                                font { family: stage.paper ? stage.serif : stage.family; pixelSize: stage.px * 0.58; weight: Font.DemiBold }
                            }
                        }
                    }
                }
            }
        }

        // ── One word ──
        Item {
            id: solo
            anchors.fill: sheet
            visible: stage.shown === "word"
            readonly property var line: stage.shown === "word" && !stage.resting && stage.row ? stage.row : null
                readonly property int i: {
                if (!line) return -1;
                let n = -1;
                while (n + 1 < line.words.length && line.words[n + 1][0] <= stage.t + 0.05) n++;
                return n;
            }
            readonly property string word: i >= 0 ? line.words[i][1] : ""
            readonly property bool over: !!line && stage.t > line.until + 0.6
            onWordChanged: if (word) enter.restart()
            onIChanged: if (word) enter.restart()
            Text {
                id: big
                anchors { left: parent.left; right: parent.right; margins: stage.width * 0.08 }
                y: parent.height * 0.42 - height / 2
                height: stage.height * 0.36
                horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter
                text: solo.word
                textFormat: Text.PlainText
                fontSizeMode: Text.Fit
                minimumPixelSize: stage.px
                font { family: stage.family; pixelSize: Math.round(stage.px * 3.6); weight: Font.Black }
                color: solo.line && solo.line.side ? stage.other : "white"
                opacity: 0
                ParallelAnimation {
                    id: enter
                    NumberAnimation { target: big; property: "opacity"; from: 0.35; to: 1; duration: 130; easing.type: Easing.OutCubic }
                    NumberAnimation { target: big; property: "scale"; from: 0.965; to: 1; duration: 240; easing.type: Easing.OutCubic }
                }
            }
            Sung {
                anchors.horizontalCenter: parent.horizontalCenter
                y: parent.height * 0.76
                line: solo.line
                singing: !!solo.line
                opacity: solo.over ? 0 : 0.75
                Behavior on opacity { NumberAnimation { duration: 260 } }
                room: parent.width * 0.8; align: 0.5
                width: implicitWidth; height: implicitHeight
                px: stage.px * 0.62
            }
            Dots {
                x: (parent.width - width) / 2; y: parent.height * 0.42 - height / 2
                rest: stage.resting ? stage.row : null
                now: stage.resting && solo.visible
                t: now ? stage.t : 0; px: stage.px * 1.3
            }
        }

        // ── Two lines that take turns ──
        Item {
            id: bar
            anchors.fill: parent
            visible: stage.shown === "classic"
            Dots {
                x: two.x; y: two.y - stage.px * 1.1
                rest: stage.resting ? stage.row : null
                now: stage.resting && bar.visible
                t: now ? stage.t : 0; px: stage.px
            }
            Column {
                id: two
                width: Math.min(stage.width * 0.84, stage.px * 30)
                x: (parent.width - width) / 2
                anchors { bottom: parent.bottom; bottomMargin: stage.height * 0.15 }
                spacing: stage.px * 0.35
                Repeater {
                    model: 2
                    Item {
                        id: slot
                        required property int index
                        // The line of this turn, or the one after it
                        readonly property int want: stage.turn + (stage.turn % 2 === index ? 0 : 1)
                        property int have: want
                        onWantChanged: if (bar.visible && !sheet.jump) change.restart(); else { change.stop(); text.opacity = 1; have = want; }
                        width: two.width; height: Math.max(text.implicitHeight, stage.px * 1.4)
                        SequentialAnimation {
                            id: change
                            NumberAnimation { target: text; property: "opacity"; to: 0; duration: 180 }
                            ScriptAction { script: slot.have = slot.want }
                            NumberAnimation { target: text; property: "opacity"; to: 1; duration: 260; easing.type: Easing.OutCubic }
                        }
                        Sung {
                            id: text
                            line: bar.visible ? stage.lines[slot.have] ?? null : null
                            singing: !!stage.row && !stage.resting && slot.have === stage.turn
                            px: stage.px * 1.2
                            room: parent.width
                            align: slot.index
                            x: (parent.width - width) * align
                            width: implicitWidth; height: implicitHeight
                            outline: true
                            dim: 1
                            lit: line && line.side ? stage.other : stage.bright
                        }
                    }
                }
            }
        }

        // ── The cover, large ──
        Column {
            visible: stage.shown === "cover" && stage.some
            readonly property real side: Math.min(stage.height * 0.5, stage.width * 0.28)
            x: stage.width * 0.1
            width: side
            anchors.verticalCenter: parent.verticalCenter
            spacing: stage.height * 0.028
            Rectangle {
                width: parent.side; height: width; radius: width * 0.045
                color: "#14ffffff"
                Image {
                    id: large
                    anchors.fill: parent
                    source: stage.shown === "cover" ? stage.art : ""
                    sourceSize: Qt.size(900, 900)
                    fillMode: Image.PreserveAspectCrop
                    asynchronous: true
                    layer.enabled: true
                    layer.effect: MultiEffect { maskEnabled: true; maskSource: round; maskThresholdMin: 0.5; maskSpreadAtMin: 1 }
                }
                Item { id: round; anchors.fill: parent; visible: false; layer.enabled: true; Rectangle { anchors.fill: parent; radius: width * 0.045 } }
            }
            Column {
                width: parent.width
                spacing: 4
                Text { width: parent.width; elide: Text.ElideRight; text: stage.title; textFormat: Text.PlainText; color: "white"; font { family: stage.family; pixelSize: stage.height * 0.028; weight: Font.Bold } }
                Text { width: parent.width; elide: Text.ElideRight; text: stage.artist; textFormat: Text.PlainText; color: "white"; opacity: 0.6; font { family: stage.family; pixelSize: stage.height * 0.02 } }
            }
        }
    }
    Text {
        anchors.centerIn: parent
        visible: !stage.some
        text: stage.empty
        color: stage.paper ? "#6a6259" : "#c8c8c8"
        font { family: stage.family; pixelSize: stage.px * 0.6 }
    }

    // ── What is playing ──
    Row {
        x: note.edge
        anchors { bottom: parent.bottom; bottomMargin: stage.height * 0.05 }
        spacing: 16
        visible: stage.some && stage.shown !== "cover"
        Image {
            width: stage.height * 0.062; height: width
            visible: status === Image.Ready
            source: stage.art
            sourceSize: Qt.size(160, 160)
            fillMode: Image.PreserveAspectCrop
            asynchronous: true
            layer.enabled: true
            layer.effect: MultiEffect { maskEnabled: true; maskSource: corner; maskThresholdMin: 0.5; maskSpreadAtMin: 1 }
            Item { id: corner; anchors.fill: parent; visible: false; layer.enabled: true; Rectangle { anchors.fill: parent; radius: 10 } }
        }
        Column {
            anchors.verticalCenter: parent.verticalCenter
            spacing: 2
            Text { text: stage.title; textFormat: Text.PlainText; color: stage.ink; font { family: stage.family; pixelSize: stage.height * 0.019; weight: Font.DemiBold } }
            Text { text: stage.artist; textFormat: Text.PlainText; color: stage.ink; opacity: 0.6; font { family: stage.family; pixelSize: stage.height * 0.016 } }
        }
    }
    Text {
        id: note
        function show(what) { text = what; opacity = 0.75; quiet.restart(); }
        readonly property real edge: (stage.width - Math.min(stage.width * 0.78, stage.px * 26)) / 2
        x: stage.width - edge - width
        anchors { bottom: parent.bottom; bottomMargin: stage.height * 0.05 + 10 }
        opacity: 0
        Behavior on opacity { NumberAnimation { duration: 300 } }
        textFormat: Text.PlainText
        color: stage.ink
        font { family: stage.family; pixelSize: stage.height * 0.016 }
        Timer { id: quiet; interval: 3500; onTriggered: note.opacity = 0 }
    }
}
