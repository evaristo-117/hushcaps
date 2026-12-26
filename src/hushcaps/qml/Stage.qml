// The whole song, for the full screen. Plain Qt Quick, like Captions.qml: give
// it the `song` and `at` events of `hushcaps --json --lyrics` through song() and
// place(). It has no words of its own: `hint` and `empty` come from outside.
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

    property string title: ""
    property string artist: ""
    property var rows: []               // the lines, and the rests between them
    property int cur: -1                // the row being sung, or the last one that was
    property real t: 0                  // seconds of the song
    property real at: 0
    property real since: Date.now()
    property bool running: false
    readonly property bool some: rows.length > 0
    readonly property int px: Math.round(Math.min(height * 0.054, width * 0.036) * size)
    readonly property var curve: [0.4, 0, 0.12, 1, 1, 1]
    readonly property real restful: 5   // seconds without voice that deserve the dots

    // {title, artist, lines: [{words: [[second, word]], until, side, back, whole}]} or null
    function song(e) {
        const list = [];
        let end = 0;
        for (const l of e ? e.lines : []) {
            const from = l.words[0][0];
            if (from - end >= stage.restful) list.push({ rest: true, from: end + (list.length ? 0.6 : 0), until: from - 0.2 });
            list.push({ rest: false, from: from, until: l.until, words: l.words, side: l.side || 0, back: l.back || "", whole: !!l.whole });
            end = Math.max(end, l.until);
        }
        stage.cur = -1;
        stage.title = e ? e.title : "";
        stage.artist = e ? e.artist : "";
        stage.rows = list;
        sheet.jump = true;
        stage.tick();
    }
    function place(at, running) {
        const before = stage.t;
        stage.at = at; stage.since = Date.now(); stage.running = running;
        if (Math.abs(at - before) > 2) sheet.jump = true;
        stage.tick();
    }
    function tick() {
        stage.t = stage.at + (stage.running ? (Date.now() - stage.since) / 1000 : 0);
        // It moves a little before the voice: the eye has to get there first
        const now = stage.t + 0.25, l = stage.rows;
        let i = stage.cur;
        if (i >= l.length || (i >= 0 && l[i].from > now)) i = -1;
        while (i + 1 < l.length && l[i + 1].from <= now) i++;
        if (i !== stage.cur) stage.cur = i;
        Qt.callLater(() => sheet.jump = false);
    }
    function hinted() { if (stage.hint) note.show(stage.hint); }
    function say(text) { note.show(text); }

    FrameAnimation { running: stage.open && stage.visible && stage.running && stage.some; onTriggered: stage.tick() }

    clip: true
    // ── Behind: the cover, out of focus and dark ──
    Rectangle { anchors.fill: parent; color: "#0b0b10" }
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
        opacity: cover.status === Image.Ready ? 1 : 0
        Behavior on opacity { NumberAnimation { duration: 700 } }
    }
    Rectangle { anchors.fill: parent; color: "black"; opacity: 0.62 }

    // ── The words ──
    Item {
        id: sheet
        anchors { fill: parent; topMargin: stage.height * 0.07; bottomMargin: stage.height * 0.15 }
        clip: true
        property bool jump: true
        Column {
            id: column
            width: Math.min(stage.width * 0.78, stage.px * 26)
            anchors.horizontalCenter: parent.horizontalCenter
            readonly property Item here: stage.cur >= 0 ? all.itemAt(stage.cur) : null
            y: sheet.height * 0.4 - (here ? here.y + here.height / 2 : 0)
            Behavior on y { enabled: !sheet.jump; NumberAnimation { duration: 620; easing.type: Easing.BezierSpline; easing.bezierCurve: stage.curve } }
            Repeater {
                id: all
                model: stage.rows
                Item {
                    id: row
                    required property var modelData
                    required property int index
                    readonly property int d: index - stage.cur
                    readonly property bool now: d === 0
                    readonly property bool singing: now && !modelData.rest
                    width: column.width
                    // A rest only takes up room while it lasts
                    height: modelData.rest ? (now ? stage.px * 1.9 : 0) : body.implicitHeight + stage.px * 0.62
                    Behavior on height { enabled: row.modelData.rest && !sheet.jump; NumberAnimation { duration: 480; easing.type: Easing.OutCubic } }
                    opacity: now ? 1 : d < 0 ? 0.26 : Math.max(0.16, 0.5 - 0.08 * d)
                    Behavior on opacity { enabled: !sheet.jump; NumberAnimation { duration: 420; easing.type: Easing.OutCubic } }
                    // Gone before the edge cuts them
                    readonly property real above: y + column.y
                    readonly property real edge: Math.max(0, Math.min(1, above / (sheet.height * 0.12), (sheet.height - above - height) / (sheet.height * 0.12)))
                    // Only what can be seen is drawn
                    visible: Math.abs(d) < 14

                    // Three dots that fill up until the voice comes in
                    Row {
                        visible: row.modelData.rest && opacity > 0
                        opacity: row.now ? 1 : 0
                        Behavior on opacity { NumberAnimation { duration: 260 } }
                        anchors.verticalCenter: parent.verticalCenter
                        spacing: stage.px * 0.36
                        Repeater {
                            model: row.modelData.rest ? 3 : 0
                            Rectangle {
                                required property int index
                                readonly property real part: !row.now ? 0 : Math.max(0, Math.min(1,
                                    3 * (stage.t - row.modelData.from) / Math.max(0.1, row.modelData.until - row.modelData.from) - index))
                                width: stage.px * 0.34; height: width; radius: width / 2
                                color: "white"; opacity: 0.25 + 0.75 * part; scale: 0.85 + 0.15 * part
                            }
                        }
                    }

                    Column {
                        id: body
                        visible: !row.modelData.rest
                        opacity: row.now ? 1 : row.edge
                        width: parent.width
                        spacing: stage.px * 0.12
                        scale: row.now ? 1 : 0.94
                        transformOrigin: row.modelData.side ? Item.Right : Item.Left
                        Behavior on scale { enabled: !sheet.jump; NumberAnimation { duration: 460; easing.type: Easing.BezierSpline; easing.bezierCurve: stage.curve } }
                        Flow {
                            // The other voice, against the right edge
                            x: row.modelData.side ? parent.width - width + stage.px * 0.27 : 0
                            width: Math.min(used + 2, parent.width * (row.modelData.side ? 0.86 : 1))
                            readonly property real used: {
                                let w = 0;
                                for (let i = 0; i < words.count; i++) { const o = words.itemAt(i); if (o) w += o.width; }
                                return w;
                            }
                            Repeater {
                                id: words
                                model: row.modelData.rest ? [] : row.modelData.words
                                Item {
                                    id: word
                                    required property var modelData
                                    required property int index
                                    readonly property var all: row.modelData.words
                                    readonly property real end: index + 1 < all.length ? Math.min(all[index + 1][0], modelData[0] + 1.6) : Math.max(row.modelData.until, modelData[0] + 0.15)
                                    // How much of it has been sung
                                    readonly property real part: !row.singing ? 0 : row.modelData.whole ? 1
                                        : Math.max(0, Math.min(1, (stage.t - modelData[0]) / Math.max(0.05, end - modelData[0])))
                                    width: under.implicitWidth + stage.px * 0.27
                                    height: under.implicitHeight
                                    Text {
                                        id: under
                                        text: word.modelData[1]
                                        textFormat: Text.PlainText
                                        color: "white"
                                        opacity: row.singing ? 0.36 : 1
                                        Behavior on opacity { enabled: !sheet.jump; NumberAnimation { duration: 300 } }
                                        font { family: stage.family; pixelSize: stage.px; weight: Font.Bold }
                                    }
                                    Item {
                                        visible: word.part > 0
                                        clip: true
                                        width: under.implicitWidth * word.part; height: parent.height
                                        Text { text: under.text; textFormat: Text.PlainText; color: "white"; font: under.font }
                                    }
                                }
                            }
                        }
                        Text {
                            visible: !!row.modelData.back
                            width: parent.width
                            text: row.modelData.back || ""
                            textFormat: Text.PlainText
                            wrapMode: Text.WordWrap
                            horizontalAlignment: row.modelData.side ? Text.AlignRight : Text.AlignLeft
                            color: "white"; opacity: 0.6
                            font { family: stage.family; pixelSize: stage.px * 0.58; weight: Font.DemiBold }
                        }
                    }
                }
            }
        }
    }
    Text {
        anchors.centerIn: parent
        visible: !stage.some
        text: stage.empty
        color: "#c8c8c8"
        font { family: stage.family; pixelSize: stage.px * 0.6 }
    }

    // ── What is playing ──
    Row {
        x: (stage.width - column.width) / 2
        anchors { bottom: parent.bottom; bottomMargin: stage.height * 0.05 }
        spacing: 16
        visible: stage.some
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
            Text { text: stage.title; textFormat: Text.PlainText; color: "white"; font { family: stage.family; pixelSize: stage.height * 0.019; weight: Font.DemiBold } }
            Text { text: stage.artist; textFormat: Text.PlainText; color: "white"; opacity: 0.6; font { family: stage.family; pixelSize: stage.height * 0.016 } }
        }
    }
    Text {
        id: note
        function show(what) { text = what; opacity = 0.75; quiet.restart(); }
        x: (stage.width + column.width) / 2 - width
        anchors { bottom: parent.bottom; bottomMargin: stage.height * 0.05 + 10 }
        opacity: 0
        Behavior on opacity { NumberAnimation { duration: 300 } }
        textFormat: Text.PlainText
        color: "white"
        font { family: stage.family; pixelSize: stage.height * 0.016 }
        Timer { id: quiet; interval: 3500; onTriggered: note.opacity = 0 }
    }
}
