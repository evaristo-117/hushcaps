import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts
import QtQuick.Window

Window {
    id: win
    required property var app
    readonly property var values: app.values
    function t(text) { return app.tr_(text); }

    title: "hushcaps · " + t("Settings")
    width: 680; height: 760
    minimumWidth: 520; minimumHeight: 420
    color: "#121217"

    readonly property color ink: "#f0f0f5"
    readonly property color soft: "#a0a0b0"
    readonly property color accent: "#8f7be8"

    component Title: Text {
        Layout.topMargin: 14
        color: win.accent
        font { pixelSize: 13; weight: Font.DemiBold }
    }
    component Box: Rectangle {
        default property alias rows: inner.data
        Layout.fillWidth: true
        implicitHeight: inner.implicitHeight + 16
        radius: 14
        color: "#1b1b23"
        ColumnLayout { id: inner; anchors { left: parent.left; right: parent.right; top: parent.top; margins: 8; leftMargin: 16; rightMargin: 16 } spacing: 2 }
    }
    component Line: RowLayout {
        id: ln
        property string label
        property string hint: ""
        default property alias content: slot.data
        Layout.fillWidth: true
        Layout.topMargin: 6; Layout.bottomMargin: 6
        spacing: 16
        opacity: enabled ? 1 : 0.5
        ColumnLayout {
            Layout.fillWidth: true
            Layout.preferredWidth: 1
            spacing: 2
            Text { Layout.fillWidth: true; text: ln.label; color: win.ink; font.pixelSize: 14; wrapMode: Text.WordWrap }
            Text { Layout.fillWidth: true; visible: text; text: ln.hint; color: win.soft; font.pixelSize: 12; wrapMode: Text.WordWrap }
        }
        RowLayout { id: slot; Layout.fillWidth: true; Layout.preferredWidth: 1; Layout.alignment: Qt.AlignVCenter }
    }
    // One of a few: [[value, label], ...]
    component Choice: Flow {
        id: ch
        property var options: []
        property var current
        signal picked(var value)
        Layout.fillWidth: true
        spacing: 6
        Repeater {
            model: ch.options
            AbstractButton {
                id: b
                required property var modelData
                readonly property bool chosen: modelData[0] === ch.current
                checked: chosen
                Accessible.role: Accessible.RadioButton
                Accessible.name: modelData[1]
                onClicked: ch.picked(modelData[0])
                padding: 7; leftPadding: 13; rightPadding: 13
                contentItem: Text { text: b.modelData[1]; color: b.chosen ? "white" : win.ink; font { pixelSize: 13; weight: b.chosen ? Font.DemiBold : Font.Normal } }
                background: Rectangle {
                    radius: height / 2
                    color: b.chosen ? "#6a56c8" : b.hovered ? "#34343f" : "#292933"
                    border { width: b.visualFocus ? 2 : 0; color: win.ink }
                    Behavior on color { ColorAnimation { duration: 140 } }
                }
            }
        }
    }
    component Flip: Switch {
        id: sw
        property bool value
        signal turned(bool value)
        Layout.alignment: Qt.AlignRight
        checked: value
        onToggled: { const wanted = checked; checked = Qt.binding(() => sw.value); turned(wanted); }
        indicator: Rectangle {
            x: sw.leftPadding; anchors.verticalCenter: parent.verticalCenter
            implicitWidth: 44; implicitHeight: 24; radius: 12
            color: sw.value ? "#6a56c8" : "#3a3a46"
            border { width: sw.visualFocus ? 2 : 0; color: win.ink }
            Behavior on color { ColorAnimation { duration: 160 } }
            Rectangle {
                x: sw.value ? 23 : 3; y: 3; width: 18; height: 18; radius: 9; color: "white"
                Behavior on x { NumberAnimation { duration: 180; easing.type: Easing.OutCubic } }
            }
        }
    }
    component Slide: RowLayout {
        id: sl
        property real value
        property real from: 0
        property real to: 100
        property real step: 1
        property string unit: ""
        signal moved(real value)
        spacing: 12
        Slider {
            id: bar
            Layout.fillWidth: true
            from: sl.from; to: sl.to; stepSize: sl.step; value: sl.value
            onMoved: sl.moved(value)
            background: Rectangle {
                x: bar.leftPadding; y: (bar.height - height) / 2
                width: bar.availableWidth; height: 5; radius: 3; color: "#3a3a46"
                Rectangle { width: bar.visualPosition * parent.width; height: 5; radius: 3; color: "#6a56c8" }
            }
            handle: Rectangle {
                x: bar.leftPadding + bar.visualPosition * (bar.availableWidth - width); y: (bar.height - height) / 2
                width: 18; height: 18; radius: 9; color: "white"
                border { width: bar.visualFocus ? 3 : 0; color: win.accent }
            }
        }
        Text { Layout.preferredWidth: 68; horizontalAlignment: Text.AlignRight; text: Math.round(sl.value) + " " + sl.unit; color: win.soft; font.pixelSize: 13 }
    }
    component Push: AbstractButton {
        id: pu
        property bool strong: false
        padding: 9; leftPadding: 18; rightPadding: 18
        contentItem: Text { text: pu.text; color: win.ink; font { pixelSize: 13; weight: Font.DemiBold } horizontalAlignment: Text.AlignHCenter }
        background: Rectangle {
            radius: height / 2
            color: pu.strong ? (pu.hovered ? "#7a66d8" : "#6a56c8") : pu.hovered ? "#3c3c49" : "#2c2c37"
            border { width: pu.visualFocus ? 2 : 0; color: win.ink }
        }
    }

    ScrollView {
        id: scroll
        anchors.fill: parent
        contentWidth: availableWidth
        ColumnLayout {
            x: 24; width: scroll.availableWidth - 48
            spacing: 8

            RowLayout {
                Layout.topMargin: 20
                Layout.fillWidth: true
                ColumnLayout {
                    Layout.fillWidth: true
                    spacing: 2
                    Text { text: win.t("Subtitles"); color: win.ink; font { pixelSize: 22; weight: Font.DemiBold } }
                    Text { id: status; text: note.running ? note.text : win.app.message || win.t(win.app.on ? "On" : "Off"); color: win.soft; font.pixelSize: 13 }
                    Timer { id: note; property string text; interval: 4000 }
                    Connections { target: win.app; function onTold(text) { note.text = text; note.restart(); } }
                }
                Item { Layout.fillWidth: true }
                Push { strong: !win.app.on; text: win.t(win.app.on ? "Turn off" : "Turn on"); onClicked: win.app.toggle() }
            }

            // ── a sample that is always moving ──
            Rectangle {
                Layout.topMargin: 8
                Layout.fillWidth: true
                Layout.preferredHeight: 170
                radius: 14
                clip: true
                gradient: Gradient {
                    GradientStop { position: 0; color: "#4a5568" }
                    GradientStop { position: 1; color: "#232a36" }
                }
                Captions {
                    id: sample
                    // At its real size and then shrunk, to keep the proportions
                    readonly property real factor: 0.56
                    width: parent.width / factor; height: (parent.height - 36) / factor
                    y: 18
                    scale: factor
                    transformOrigin: Item.TopLeft
                    look: win.values.look; glow: win.values.glow; size: win.values.size
                    above: win.values.position === "top"
                    family: Application.font.family
                }
                Timer {
                    property int i: 0
                    readonly property var lines: ["This is how subtitles will look", "when you cannot turn the sound on.",
                        "Each word lights up as it is said,", "and in the silences they rest."].map(win.t)
                    running: win.visible
                    interval: 300
                    onTriggered: {
                        const words = lines[i].split(" "), last = i === lines.length - 1;
                        const e = { line: lines[i], words: words.map((w, k) => [0.3 + k * 0.32, w]) };
                        if (!last) e.next = lines[i + 1];
                        sample.line(e);
                        interval = (words.length * 0.32 + (last ? 4.2 : 0.35)) * 1000;
                        i = (i + 1) % lines.length;
                        restart();
                    }
                }
            }

            Title { text: win.t("Look") }
            Box {
                Line {
                    label: win.t("Style")
                    Choice {
                        options: [["lyrics", win.t("Lyrics")], ["cinema", win.t("Cinema")], ["island", win.t("Island")], ["ai", win.t("AI")]]
                        current: win.values.look; onPicked: v => win.app.set("look", v)
                    }
                }
                Line {
                    visible: win.values.look === "ai"
                    label: win.t("Light")
                    Choice {
                        options: [["follow", win.t("Following")], ["dawn", win.t("Dawn")], ["arrive", win.t("On arrival")], ["outline", win.t("Outline")]]
                        current: win.values.glow; onPicked: v => win.app.set("glow", v)
                    }
                }
                Line { label: win.t("Size"); Slide { value: win.values.size * 100; from: 70; to: 150; step: 5; unit: "%"; onMoved: v => win.app.set("size", Math.round(v) / 100) } }
                Line {
                    label: win.t("Position")
                    Choice { options: [["bottom", win.t("Bottom")], ["top", win.t("Top")]]; current: win.values.position; onPicked: v => win.app.set("position", v) }
                }
                Line { label: win.t("Distance from the edge"); Slide { value: win.values.margin; from: 10; to: 400; step: 2; unit: "px"; onMoved: v => win.app.set("margin", v) } }
            }

            Title { text: win.t("What is read") }
            Box {
                Line {
                    label: win.t("Language of the voice")
                    hint: win.t("The first time, it downloads the model of that language.")
                    Choice { options: [["es", "Español"], ["en", "English"], ["fr", "Français"], ["de", "Deutsch"]]; current: win.values.lang; onPicked: v => win.app.set("lang", v) }
                }
                Line {
                    label: win.t("Line length")
                    hint: win.t("Shorter ones come out sooner, but go by faster.")
                    Slide { value: win.values.letters; from: 24; to: 60; unit: win.t("letters"); onMoved: v => win.app.set("letters", v) }
                }
                Line {
                    enabled: win.app.can.lyrics
                    label: win.t("Lyrics of the songs")
                    hint: win.app.can.lyrics ? win.t("With music. It goes online: lrc.red and LRCLIB get the title and the artist, never the sound.")
                                             : win.t("It needs playerctl, on Linux.")
                    Flip { value: win.values.lyrics && win.app.can.lyrics; onTurned: v => win.app.set("lyrics", v) }
                }
                Line {
                    enabled: win.app.can.youtube
                    label: win.t("YouTube captions")
                    hint: win.app.can.youtube ? win.t("No delay. It goes online: YouTube gets which video you watch and your language, never the sound.")
                        : win.t("Not available here: it needs Linux, playerctl and yt-dlp.")
                    Flip { value: win.values.youtube && win.app.can.youtube; onTurned: v => win.app.set("youtube", v) }
                }
                Line {
                    visible: win.app.can.youtube && win.values.youtube
                    label: win.t("Language of the captions")
                    Choice {
                        options: [["", win.t("The system's")], ["es", "Español"], ["en", "English"], ["fr", "Français"], ["de", "Deutsch"], ["pt", "Português"], ["it", "Italiano"]]
                        current: win.values.captions_lang; onPicked: v => win.app.set("captions_lang", v)
                    }
                }
                Line {
                    visible: win.app.can.youtube && win.values.youtube
                    enabled: win.app.can.translate
                    label: win.t("Translate on this computer")
                    hint: win.app.can.translate ? win.t("Between English and Spanish, if there are none in your language. Downloads 80 MB once.")
                        : win.t("Needs the translator: see the README.")
                    Flip { value: win.values.translate && win.app.can.translate; onTurned: v => win.app.set("translate", v) }
                }
            }

            Title { text: win.t("Transcripts") }
            RowLayout {
                spacing: 8
                Push { text: win.t("Save the transcript"); onClicked: win.app.save() }
                Push { text: win.t("Open the folder"); onClicked: win.app.openFolder() }
            }
            Text {
                Layout.fillWidth: true; Layout.topMargin: 10
                text: win.t("Changes in “What is read” restart the subtitles: save the transcript first if you want it.")
                color: win.soft; font.pixelSize: 12; wrapMode: Text.WordWrap
            }
            RowLayout {
                Layout.fillWidth: true; Layout.bottomMargin: 20
                Text {
                    Layout.fillWidth: true
                    text: win.t("Everything happens on this computer: the sound is not sent or stored. No telemetry.")
                    color: win.soft; font.pixelSize: 12; wrapMode: Text.WordWrap
                }
                Push { text: win.t("Quit"); onClicked: win.app.quit() }
            }
        }
    }
}
