// The subtitles, drawn. Plain Qt Quick, for anything that can show it: give it
// the events of `hushcaps --json` through line() and it does the rest.
import QtQuick
import QtQuick.Effects
import "Tones.js" as Tones

Item {
    id: view

    property string look: "lyrics"      // lyrics, cinema, island, ai
    property string glow: "follow"      // of ai: follow, dawn, arrive, outline
    property real size: 1
    property string family: "sans-serif"
    property bool above: false            // against the upper edge
    property string message: ""         // shown while there is nothing said

    // 0 = somebody talks, 1 = just went quiet, 2 = quiet for a while
    property int calm: 2
    readonly property bool quiet: calm > 0
    readonly property bool still: calm === 2 && !message    // nothing on screen

    property real t: 0                  // seconds, on the clock of the words
    property real origin: Date.now()
    property real until: 0
    property int cur: -1
    property int serial: 0
    property real ahead: 0              // 1 = the next line is known
    readonly property var curve: [0.4, 0, 0.12, 1, 1, 1]
    readonly property real room: Math.max(200, width - 40)

    implicitWidth: 1100
    implicitHeight: 200 * size

    property bool paused: false         // the video is
    property bool hid: false            // and the line has gone away until it goes on
    property bool timed: false          // the last line came with its times
    property real since: 0
    property real ending: 0             // when the line is over

    ListModel { id: lines }

    // {line, words: [[seconds from now, word]], next, until}; the last three if known
    function line(e) {
        paused = hid = false;
        away.stop();
        timed = !!e.words;
        t = (Date.now() - origin) / 1000;
        const texts = e.words ? e.words.map(w => w[1]) : e.line.split(/\s+/);
        // Without times the light runs through it once
        const times = e.words ? e.words.map(w => t + w[0]) : texts.map((_, i) => t + i * 0.07);
        const json = JSON.stringify(texts);
        // After a while the old lines are no longer context, they are clutter
        if (calm === 2) lines.clear();
        const last = lines.count - 1;
        const waiting = last >= 0 && lines.get(last).n > cur;
        if (waiting && lines.get(last).texts === json) {
            lines.setProperty(last, "times", JSON.stringify(times));
        } else {
            if (waiting) lines.remove(last);
            lines.append({ n: ++serial, texts: json, times: JSON.stringify(times) });
        }
        cur = lines.get(lines.count - 1).n;
        if (e.next) lines.append({ n: ++serial, texts: JSON.stringify(e.next.split(/\s+/)), times: "[]" });
        ahead = e.next ? 1 : 0;
        while (lines.count > 5) lines.remove(0);
        until = times[times.length - 1] + 0.3;
        calm = 0;
        hush.interval = Math.max(500, (until - t) * 1000 + (e.words ? 1400 : 3500),
            // A song says how long the line is held
            e.until ? e.until * 1000 + 900 : 0);
        hush.restart();
        ending = Date.now() + hush.interval;
        gone.stop();
    }
    // The other events, `state`: "paused" stops the line at its word and soon
    // hides it, "playing" brings it back and goes on from there and "stopped" takes it away
    function pace(state) {
        if (state === "paused" && !paused && timed) {
            paused = true;
            since = Date.now();
            hush.stop();
            away.restart();
        } else if (state === "playing" && paused) {
            const lasted = Date.now() - since;
            origin += lasted;
            ending += lasted;
            paused = false;
            away.stop();
            if (hid) calm = 0;
            hid = false;
            if (calm === 0) { hush.interval = Math.max(500, ending - Date.now()); hush.restart(); }
        } else if (state === "stopped" && timed) {
            leave();
        }
    }
    // Fades away with what it has on
    function leave() { paused = hid = false; away.stop(); hush.stop(); gone.stop(); calm = 2; }
    function clear() { paused = hid = false; away.stop(); hush.stop(); gone.stop(); lines.clear(); cur = -1; calm = 2; }

    Timer { id: hush; onTriggered: { view.calm = 1; gone.restart(); } }
    Timer { id: gone; interval: 5000; onTriggered: view.calm = 2 }
    // Out of the way while paused, but not in a pause so short that it would blink
    Timer { id: away; interval: 1500; onTriggered: if (view.calm === 0) { view.hid = true; view.calm = 2; } }
    // Only while there are words to light
    FrameAnimation {
        running: view.visible && !view.paused && view.t < view.until
        onTriggered: view.t = (Date.now() - view.origin) / 1000
    }
    Behavior on ahead { NumberAnimation { duration: 480; easing.type: Easing.BezierSpline; easing.bezierCurve: view.curve } }

    component Glide: NumberAnimation { duration: 500; easing.type: Easing.BezierSpline; easing.bezierCurve: view.curve }
    // What all of them share: their place, and coming and going
    component Look: Item {
        property string name
        property bool shown: true
        anchors.horizontalCenter: parent.horizontalCenter
        y: view.above ? 0 : view.height - height
        opacity: view.look === name && shown && lines.count > 0 ? 1 : 0
        visible: opacity > 0
        Behavior on opacity { NumberAnimation { duration: 280; easing.type: Easing.OutCubic } }
    }

    // ── A word about what is going on ──
    Rectangle {
        anchors.horizontalCenter: parent.horizontalCenter
        y: view.above ? 0 : view.height - height
        width: note.implicitWidth + 44; height: note.implicitHeight + 24; radius: height / 2
        color: Qt.rgba(0, 0, 0, 0.84)
        opacity: view.message && view.calm === 2 ? 1 : 0
        visible: opacity > 0
        Behavior on opacity { NumberAnimation { duration: 240 } }
        Text {
            id: note
            anchors.centerIn: parent
            // Keeps its text while it fades
            property string kept: ""
            text: view.message || kept
            onTextChanged: note.kept = note.text
            color: "#c8c8c8"
            font { family: view.family; pixelSize: 16 }
        }
    }

    // ── Lyrics: the line before, this one lighting up, the one to come ──
    Look {
        name: "lyrics"
        shown: view.calm === 0
        width: Math.min(view.room, 960 * view.size)
        height: 30 + Math.max(1, Math.min(3, lines.count)) * step
        Behavior on height { enabled: lyrics.visible; Glide {} }
        readonly property real step: 46 * view.size
        id: lyrics
        Rectangle { anchors.fill: parent; radius: 22; color: Qt.rgba(0, 0, 0, 0.8) }
        Item {
            anchors.fill: parent
            clip: true
            Repeater {
                model: lines
                Item {
                    id: ln
                    required property int n
                    required property string texts
                    required property string times
                    readonly property int d: n - view.cur
                    property real place: 2
                    onDChanged: place = d
                    Component.onCompleted: place = d
                    Behavior on place { NumberAnimation { duration: 540; easing.type: Easing.BezierSpline; easing.bezierCurve: view.curve } }
                    readonly property real far: Math.abs(place)
                    x: 32
                    height: lyrics.step
                    y: lyrics.height - 15 - (view.ahead - place + 1) * lyrics.step
                    scale: 1 - 0.2 * Math.min(1, far)
                    transformOrigin: Item.Left
                    // With nothing to come there are two lines above, not one
                    opacity: far <= 1 ? 1 - 0.6 * far : Math.max(0, 0.4 * (3 - view.ahead - far) / (2 - view.ahead))
                    visible: opacity > 0
                    Words {
                        owner: view
                        anchors.verticalCenter: parent.verticalCenter
                        transformOrigin: Item.Left
                        texts: JSON.parse(ln.texts); times: JSON.parse(ln.times)
                        px: 30 * view.size; limit: lyrics.width - 64
                        live: ln.d === 0; said: ln.d < 0
                        dark: ln.d > 0 ? 0.8 : 0.36
                        Behavior on dark { NumberAnimation { duration: 400 } }
                    }
                }
            }
        }
    }

    // ── Cinema: no box, each word comes up as it is said ──
    Look {
        id: cinema
        name: "cinema"
        width: view.room; height: 60 * view.size
        layer.enabled: visible
        layer.effect: MultiEffect { shadowEnabled: true; shadowColor: "black"; shadowBlur: 0.7; blurMax: 28; autoPaddingEnabled: true }
        Repeater {
            model: lines
            Item {
                id: ci
                required property int n
                required property string texts
                required property string times
                readonly property int d: n - view.cur
                readonly property bool here: d === 0 && !view.quiet
                anchors.fill: parent
                opacity: here ? 1 : 0
                visible: opacity > 0
                Behavior on opacity { NumberAnimation { duration: ci.here ? 160 : 260; easing.type: Easing.OutCubic } }
                transform: Translate { y: ci.d < 0 ? -26 : 0; Behavior on y { NumberAnimation { duration: 300; easing.type: Easing.OutCubic } } }
                Words {
                    owner: view
                    anchors.centerIn: parent
                    texts: JSON.parse(ci.texts); times: JSON.parse(ci.times)
                    px: 34 * view.size; limit: cinema.width
                    live: ci.d === 0; said: ci.d < 0; dark: 0; rises: true
                }
            }
        }
    }

    // ── Island: a pill as wide as the line, three dots when it goes quiet ──
    Look {
        id: island
        name: "island"
        shown: view.calm < 2
        property real text: 120
        width: view.quiet ? 74 : text + 48
        height: view.quiet ? 30 : 62 * view.size
        Behavior on width { Glide {} }
        Behavior on height { Glide {} }
        Rectangle {
            anchors.fill: parent
            radius: height / 2
            color: Qt.rgba(0, 0, 0, 0.84)
            clip: true
            Repeater {
                model: lines
                Item {
                    id: is
                    required property int n
                    required property string texts
                    required property string times
                    readonly property int d: n - view.cur
                    readonly property bool here: d === 0 && !view.quiet
                    property real off: d < 0 ? -30 : d > 0 ? 30 : 0
                    Behavior on off { Glide {} }
                    width: parent.width; height: parent.height; y: off
                    opacity: here ? 1 : 0
                    visible: opacity > 0 || d === 0
                    Behavior on opacity { NumberAnimation { duration: is.here ? 300 : 160 } }
                    Binding { target: island; property: "text"; value: iw.width * iw.fit; when: is.d === 0; restoreMode: Binding.RestoreNone }
                    Words {
                        id: iw
                        owner: view
                        anchors.centerIn: parent
                        texts: JSON.parse(is.texts); times: JSON.parse(is.times)
                        px: 28 * view.size; limit: view.room - 48
                        live: is.d === 0; said: is.d < 0
                    }
                }
            }
            Row {
                anchors.centerIn: parent
                spacing: 7
                opacity: view.quiet ? 1 : 0
                visible: opacity > 0
                Behavior on opacity { NumberAnimation { duration: 200 } }
                Repeater {
                    model: 3
                    Rectangle {
                        id: dot
                        required property int index
                        width: 6; height: 6; radius: 3; color: "#d8d8d8"
                        SequentialAnimation on opacity {
                            running: island.visible && view.calm === 1; loops: Animation.Infinite
                            PauseAnimation { duration: dot.index * 180 }
                            NumberAnimation { to: 1; duration: 420; easing.type: Easing.InOutSine }
                            NumberAnimation { to: 0.3; duration: 420; easing.type: Easing.InOutSine }
                            PauseAnimation { duration: (2 - dot.index) * 180 }
                        }
                    }
                }
            }
        }
    }

    // ── AI: words born with colour, and a light in one of four ways ──
    Look {
        id: ai
        name: "ai"
        shown: view.calm < 2
        property real text: 120
        property real spot: 0           // where the word being said is
        readonly property real lead: 68 * view.size
        readonly property real open: text + lead + 36 * view.size
        width: view.quiet ? height : open
        height: (view.quiet ? 56 : 72) * view.size
        Behavior on width { Glide {} }
        Behavior on height { Glide {} }

        property real at: view.quiet ? 0.5 : Math.max(0.04, Math.min(0.96, (lead + spot) / open))
        Behavior on at { NumberAnimation { duration: 420; easing.type: Easing.OutCubic } }
        readonly property color light: Tones.at(at)
        property real hit: 0            // up with every line, then away
        property real breath: 1         // in the silences
        property real turn: 0
        readonly property bool rings: view.glow === "arrive" || view.glow === "outline"
        NumberAnimation on turn { running: ai.visible && ai.rings; from: 0; to: 360; duration: 9000; loops: Animation.Infinite }
        Connections { target: view; function onCurChanged() { if (ai.visible) flash.restart(); } }
        SequentialAnimation {
            id: flash
            NumberAnimation { target: ai; property: "hit"; to: 1; duration: 260; easing.type: Easing.OutCubic }
            NumberAnimation { target: ai; property: "hit"; to: 0; duration: 1500; easing.type: Easing.InOutSine }
        }
        SequentialAnimation {
            running: ai.visible && view.calm === 1; loops: Animation.Infinite
            onStopped: ai.breath = 1
            NumberAnimation { target: ai; property: "breath"; to: 0.4; duration: 1200; easing.type: Easing.InOutSine }
            NumberAnimation { target: ai; property: "breath"; to: 1; duration: 1200; easing.type: Easing.InOutSine }
        }

        // What spills outside
        Spot {
            visible: view.glow === "follow"
            anchors { fill: parent; margins: -1 }
            at: ai.at; tint: ai.light; reach: view.quiet ? 0.5 : 0.13
            opacity: 0.6 * ai.breath
            layer.enabled: visible
            layer.effect: MultiEffect { blurEnabled: true; blur: 1; blurMax: 28; autoPaddingEnabled: true }
        }
        Rectangle {
            visible: view.glow === "dawn"
            x: parent.width * 0.1; width: parent.width * 0.8; height: 16; radius: 8
            y: parent.height - 13
            opacity: (0.6 + 0.4 * ai.hit) * ai.breath
            gradient: Gradient {
                orientation: Gradient.Horizontal
                GradientStop { position: 0; color: Tones.list[0] }
                GradientStop { position: 0.4; color: Tones.list[1] }
                GradientStop { position: 0.7; color: Tones.list[2] }
                GradientStop { position: 1; color: Tones.list[3] }
            }
            layer.enabled: visible
            layer.effect: MultiEffect { blurEnabled: true; blur: 1; blurMax: 30; autoPaddingEnabled: true }
        }
        Ring {
            visible: ai.rings
            anchors.fill: parent; turn: ai.turn
            opacity: 0.75 * (view.glow === "outline" ? ai.breath : view.quiet ? 0.6 * ai.breath : ai.hit)
            layer.enabled: visible
            layer.effect: MultiEffect { blurEnabled: true; blur: 1; blurMax: 40; autoPaddingEnabled: true }
        }
        // The pill and its edge
        Rectangle { anchors.fill: parent; radius: height / 2; color: "#26262e" }
        Spot { visible: view.glow === "follow"; anchors.fill: parent; at: ai.at; tint: ai.light; reach: view.quiet ? 0.5 : 0.16; opacity: 0.9 * ai.breath }
        Ring { visible: ai.rings; anchors.fill: parent; turn: ai.turn; opacity: view.glow === "outline" ? 1 : ai.hit }
        Rectangle { anchors { fill: parent; margins: 1.2 } radius: height / 2; color: "#0e0e14" }
        Spot { visible: view.glow === "follow"; anchors { fill: parent; margins: 1.2 } at: ai.at; tint: ai.light; reach: view.quiet ? 0.5 : 0.17; opacity: 0.2 * ai.breath }

        Spark {
            side: 26 * view.size
            anchors.verticalCenter: parent.verticalCenter
            // Held to the left edge until the pill is as small as to centre it: with
            // a movement of its own, the edge went past it as the pill folded
            x: Math.min(28 * view.size, (ai.width - side) / 2)
            // A quarter turn with every line: it ends as it was, but it shows
            rotation: Math.max(0, view.cur) * 90
            Behavior on rotation { NumberAnimation { duration: 700; easing.type: Easing.BezierSpline; easing.bezierCurve: view.curve } }
        }
        Item {
            anchors { fill: parent; leftMargin: ai.lead; rightMargin: 14 }
            clip: true
            Repeater {
                model: lines
                Item {
                    id: ln4
                    required property int n
                    required property string texts
                    required property string times
                    readonly property int d: n - view.cur
                    readonly property bool here: d === 0 && !view.quiet
                    height: parent.height
                    opacity: here ? 1 : 0
                    visible: opacity > 0 || d === 0
                    Behavior on opacity { NumberAnimation { duration: ln4.here ? 120 : 180 } }
                    Binding { target: ai; property: "text"; value: aw.width * aw.fit; when: ln4.d === 0; restoreMode: Binding.RestoreNone }
                    Words {
                        id: aw
                        owner: view
                        anchors.verticalCenter: parent.verticalCenter
                        transformOrigin: Item.Left
                        texts: JSON.parse(ln4.texts); times: JSON.parse(ln4.times)
                        px: 28 * view.size; limit: view.room - ai.lead - 36 * view.size
                        live: ln4.d === 0; said: ln4.d < 0
                        dark: 0.22; tinted: true
                        onReached: x => ai.spot = x
                    }
                }
            }
        }
    }
}
