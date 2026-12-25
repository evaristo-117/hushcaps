// The windows of `hushcaps --window`: the subtitles over everything and the
// settings. `app` is the App of app.py.
import QtQuick
import QtQuick.Window

QtObject {
    id: root
    required property var app

    property var queue: []
    function next() {
        if (queue.length === 0) return;
        captions.line(queue[0]);
        queue = queue.slice(1);
        gap.restart();
    }
    // Two lines ready at once still go in one after the other
    property Timer gap: Timer { interval: 800; onTriggered: root.next() }

    property Connections link: Connections {
        target: root.app
        function onLine(text) {
            const e = JSON.parse(text);
            // With their times known they already come one by one
            if (e.words) { root.queue = []; captions.line(e); return; }
            root.queue = root.queue.concat([e]);
            if (!root.gap.running) root.next();
        }
        function onPace(state) { captions.pace(state); }
        function onStateChanged() { if (!root.app.on) { root.queue = []; captions.leave(); } }
        function onSettingsAsked() { settings.show(); settings.raise(); settings.requestActivate(); }
    }

    property Window overlay: Window {
        readonly property var values: root.app.values
        readonly property bool above: values.position === "top"
        // Clicks go through it. On macOS a Tool hides when another program is used
        flags: Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.WindowTransparentForInput
            | Qt.WindowDoesNotAcceptFocus | (Qt.platform.os === "osx" ? 0 : Qt.Tool)
        color: "transparent"
        title: "hushcaps"
        width: Screen.width
        height: Math.min(Screen.height, values.margin + 300)
        x: Screen.virtualX
        y: Screen.virtualY + (above ? 0 : Screen.height - height)
        // Only while there is something to show: it costs nothing the rest of the time
        visible: !captions.still || fade.running
        Timer { id: fade; interval: 500 }
        Captions {
            id: captions
            anchors {
                fill: parent
                topMargin: overlay_.above ? overlay_.values.margin : 0
                bottomMargin: overlay_.above ? 0 : overlay_.values.margin
            }
            readonly property var overlay_: root.overlay
            onStillChanged: if (still) fade.restart()
            look: overlay_.values.look
            glow: overlay_.values.glow
            size: overlay_.values.size
            above: overlay_.above
            family: Application.font.family
            message: root.app.message
        }
    }

    property Settings settings: Settings { id: settings; app: root.app }
}
