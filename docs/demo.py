"""Draws the pictures of the README with the real styles. Needs a screen and ffmpeg.

python docs/demo.py FOLDER
"""

import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

os.environ["LANGUAGE"] = os.environ["LC_ALL"] = "en_US.UTF-8"
os.environ["HUSHCAPS_CONFIG"] = str(Path(tempfile.mkdtemp()) / "config.json")
os.environ.setdefault("QT_QPA_PLATFORM", "xcb;wayland")

from PySide6.QtCore import QLocale, QTimer, QUrl  # noqa: E402
from PySide6.QtQml import QQmlApplicationEngine  # noqa: E402
from PySide6.QtQuick import QQuickWindow  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

from hushcaps import app as windows  # noqa: E402

FRAME = 60  # milliseconds; GIF counts in hundredths of a second
LOOKS = [["Lyrics", "lyrics", "follow"], ["Cinema", "cinema", "follow"],
         ["Island", "island", "follow"], ["AI", "ai", "follow"]]  # fmt: skip
LIGHTS = [["Following", "ai", "follow"], ["Dawn", "ai", "dawn"],
          ["On arrival", "ai", "arrive"], ["Outline", "ai", "outline"]]  # fmt: skip
SCENE = """
import QtQuick
import QtQuick.Window
import "%s"
Window {
    id: win
    required property var cells
    property bool over: false
    width: 1000; height: 440; visible: true; color: "#0d1117"
    readonly property var lines: ["You press play with the sound off,", "and every word is still there,", "lighting up as it is said."]
    property int i: 0
    Grid {
        anchors.centerIn: parent
        columns: 2; spacing: 10
        Repeater {
            id: all
            model: win.cells
            Rectangle {
                required property var modelData
                property alias view: cap
                width: 485; height: 210; radius: 14; color: "#38414f"; clip: true
                Text { x: 16; y: 12; text: parent.modelData[0]; color: "#c3cad6"; font { pixelSize: 15; weight: Font.DemiBold } }
                Captions {
                    id: cap
                    width: parent.width / scale; height: (parent.height - 22) / scale
                    scale: 0.6; transformOrigin: Item.TopLeft
                    look: parent.modelData[1]; glow: parent.modelData[2]; family: Application.font.family
                }
            }
        }
    }
    function each(f) { for (let k = 0; k < all.count; k++) f(all.itemAt(k).view); }
    Timer {
        running: true; interval: 500
        onTriggered: {
            if (win.i > win.lines.length) { win.over = true; return; }
            if (win.i === win.lines.length) { win.i++; win.each(v => v.leave()); interval = 700; restart(); return; }
            const words = win.lines[win.i].split(" "), last = win.i === win.lines.length - 1;
            const e = { line: win.lines[win.i], words: words.map((w, k) => [0.25 + k * 0.3, w]) };
            if (!last) e.next = win.lines[win.i + 1];
            win.each(v => v.line(e));
            interval = (words.length * 0.3 + (last ? 3.6 : 0.35)) * 1000;
            win.i++; restart();
        }
    }
}
"""


def record(cells, out):
    with tempfile.TemporaryDirectory() as folder:
        scene = Path(folder) / "scene.qml"
        scene.write_text(SCENE % QUrl.fromLocalFile(str(windows.QML)).toString(), encoding="utf-8")
        engine = QQmlApplicationEngine()
        engine.setInitialProperties({"cells": cells})
        engine.load(QUrl.fromLocalFile(str(scene)))
        window = engine.rootObjects()[0]
        frames = []
        start = time.monotonic()

        def take():
            # By the clock, so that a slow one does not change the speed
            if time.monotonic() - start >= len(frames) * FRAME / 1000:
                frames.append(window.grabWindow())
            if window.property("over"):
                clock.stop()
                QApplication.quit()

        clock = QTimer(interval=5, timeout=take)
        clock.start()
        QApplication.exec()
        window.close()
        lasted = time.monotonic() - start
        for n, picture in enumerate(frames):
            picture.save(f"{folder}/{n:04}.png")
        colors = "split[a][b];[a]palettegen=max_colors=160:stats_mode=full[p]"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-framerate", f"1000/{FRAME}",
                        "-i", f"{folder}/%04d.png", "-filter_complex",
                        f"{colors};[b][p]paletteuse=dither=bayer:bayer_scale=4:diff_mode=rectangle",
                        str(out)], check=True)  # fmt: skip
        print(
            out, len(frames), "frames,", round(lasted, 1), "s,", out.stat().st_size // 1024, "KiB"
        )


def settings(out):
    app = windows.App()
    app._can = {"youtube": True, "translate": True}
    for name, value in (("look", "ai"), ("lang", "en"), ("youtube", True), ("translate", True)):
        app.set(name, value)
    engine = windows.load(app)
    app.settingsAsked.emit()
    window = next(w for w in QApplication.topLevelWindows() if "·" in w.title())
    window.setHeight(1130)

    def take():
        QQuickWindow.grabWindow(window).save(str(out))
        QApplication.quit()

    QTimer.singleShot(2600, take)
    QApplication.exec()
    window.close()
    del engine
    print(out)


if __name__ == "__main__":
    folder = Path(sys.argv[1])
    QLocale.setDefault(QLocale("en_US"))
    qt = QApplication(["hushcaps"])
    qt.setQuitOnLastWindowClosed(False)
    record(LOOKS, folder / "styles.gif")
    record(LIGHTS, folder / "lights.gif")
    settings(folder / "settings.png")
