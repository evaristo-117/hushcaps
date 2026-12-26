"""The windows: the subtitles over everything, their settings and a tray icon.

It needs PySide6. The listening runs apart, as `hushcaps --json`; here its
lines are only handed to qml/Captions.qml.
"""

import json
import os
import shutil
import signal
import sys
import time
from pathlib import Path

if sys.platform.startswith("linux"):
    # A Wayland window cannot choose its place nor stay on top; one of X11 can
    os.environ.setdefault("QT_QPA_PLATFORM", "xcb;wayland")

from PySide6.QtCore import (
    Property,
    QFileSystemWatcher,
    QLocale,
    QObject,
    QProcess,
    QStandardPaths,
    Qt,
    QTimer,
    QUrl,
    Signal,
    Slot,
)
from PySide6.QtGui import QAction, QActionGroup, QColor, QDesktopServices, QIcon, QPainter, QPixmap
from PySide6.QtNetwork import QLocalServer, QLocalSocket
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtWidgets import QApplication, QMenu, QSystemTrayIcon

from . import config, texts, translate

QML = Path(__file__).with_name("qml")
LOOKS = (("lyrics", "Lyrics"), ("cinema", "Cinema"), ("island", "Island"), ("ai", "AI"))
# What the program that listens is started with: changing it starts it again
ENGINE = ("lang", "letters", "youtube", "lyrics", "translate", "captions_lang")


def _youtube_works():
    from .youtube import _has_yt_dlp

    return bool(sys.platform.startswith("linux") and shutil.which("playerctl") and _has_yt_dlp())


class App(QObject):
    changed = Signal()  # the settings
    stateChanged = Signal()
    line = Signal(str)  # one event, as it came
    pace = Signal(str)  # the video with captions: playing, paused or stopped
    told = Signal(str)  # something to say to the person
    settingsAsked = Signal()

    def __init__(self, args=()):
        super().__init__()
        self.args = list(args)
        self.say = texts.translator(QLocale.system().name())
        self._values = config.load()
        self._on = False
        self._message = ""
        self._buffer = b""
        self._can = {
            "youtube": _youtube_works(),
            "lyrics": bool(shutil.which("playerctl")),
            "translate": translate.available(),
        }

        self.saver = QTimer(self, singleShot=True, interval=250, timeout=self._save)
        self.again = QTimer(self, singleShot=True, interval=900, timeout=self._restart)
        self.hush = QTimer(self, singleShot=True, interval=6000, timeout=lambda: self._tell(""))
        # The same file may be edited by hand or by another program
        self.watcher = QFileSystemWatcher(self)
        self.watcher.directoryChanged.connect(self._look_again)
        self.watcher.fileChanged.connect(self._look_again)

        self.process = None

    # ── settings ──
    @Property("QVariantMap", notify=changed)
    def values(self):
        return self._values

    @Property("QVariantMap", constant=True)
    def can(self):
        return self._can

    @Slot(str, "QVariant")
    def set(self, name, value):
        default, good = config.SETTINGS[name]
        if type(default) is int:
            value = round(value)
        if not good(value) or value == self._values[name]:
            return
        self._apply({**self._values, name: value})
        self.saver.start()

    def _apply(self, values):
        engine = any(values[k] != self._values[k] for k in ENGINE)
        self._values = values
        self.changed.emit()
        if engine and self._on:
            self.again.start()

    def _save(self):
        try:
            config.save(self._values)
        except OSError as e:
            self.told.emit(str(e))
        self.watch()

    def watch(self):
        path = config.path()
        there = [str(p) for p in (path, path.parent) if p.exists()]
        if there:
            self.watcher.addPaths(there)

    def _look_again(self):
        self.watch()
        if not self.saver.isActive() and config.path().exists():
            values = config.load()
            if values != self._values:
                self._apply(values)

    @Slot(str, result=str)
    def tr_(self, text):
        return self.say(text)

    # ── the program that listens ──
    @Property(bool, notify=stateChanged)
    def on(self):
        return self._on

    @Property(str, notify=stateChanged)
    def message(self):
        return self._message

    def _tell(self, message):
        self._message = message
        self.stateChanged.emit()

    @Slot()
    def toggle(self):
        self.stop() if self._on else self.start()

    def start(self):
        self._on = True
        self._buffer = b""
        self.hush.stop()
        self._tell(self.say("Getting ready…"))
        process = self.process = QProcess(self)
        process.setProcessChannelMode(QProcess.ProcessChannelMode.ForwardedErrorChannel)
        process.readyReadStandardOutput.connect(lambda: self._read(process))
        process.finished.connect(lambda *_: self._ended(process))
        process.start(sys.executable, ["-m", "hushcaps", "--json", *self.args])

    def stop(self):
        self._on = False
        self.again.stop()
        process, self.process = self.process, None
        if process:
            process.write(b"quit\n")
            if not process.waitForFinished(1500):
                process.kill()
                process.waitForFinished(1000)
        self._tell("")

    def _restart(self):
        if self._on:
            self.stop()
            self.start()

    def _ended(self, process):
        # Only if it is the one in use: one that was told to stop is no news
        if process is self.process:
            self.process = None
            self._on = False
            self._tell("")
            self.told.emit(self.say("The subtitles have stopped"))

    def _read(self, process):
        if process is not self.process:
            return
        self._buffer += bytes(process.readAllStandardOutput())
        *whole, self._buffer = self._buffer.split(b"\n")
        for text in whole:
            try:
                event = json.loads(text)
            except ValueError:
                continue
            if "line" in event:
                self.line.emit(text.decode())
            elif event.get("state") in ("playing", "paused", "stopped"):
                self.pace.emit(event["state"])
            elif event.get("state") == "listening":
                self._tell(self.say("Listening…"))
                self.hush.start()
            elif event.get("state") == "downloading":
                self._tell(f"{self.say('Downloading the model…')} {event['percent']} %")
            elif "saved" in event:
                text = "Transcript saved" if event["saved"] else "Nothing to save yet"
                self.told.emit(self.say(text))
            elif "error" in event:
                print("hushcaps:", event["error"], file=sys.stderr)

    # ── transcripts ──
    def folder(self):
        places = QStandardPaths.StandardLocation
        return Path(QStandardPaths.writableLocation(places.DocumentsLocation)) / "hushcaps"

    @Slot()
    def save(self):
        if not self.process:
            self.told.emit(self.say("Nothing to save yet"))
            return
        path = self.folder() / time.strftime("%Y-%m-%d %H.%M.%S.txt")
        self.process.write(f"save {path}\n".encode())

    @Slot()
    def openFolder(self):
        self.folder().mkdir(parents=True, exist_ok=True)
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(self.folder())))

    @Slot()
    def quit(self):
        self.stop()
        if self.saver.isActive():
            self.saver.stop()
            self._save()
        QApplication.quit()


def icon():
    """Two lines of text in a box."""
    picture = QPixmap(64, 64)
    picture.fill(Qt.GlobalColor.transparent)
    paint = QPainter(picture)
    paint.setRenderHint(QPainter.RenderHint.Antialiasing)
    paint.setPen(Qt.PenStyle.NoPen)
    paint.setBrush(QColor("#8f7be8"))
    paint.drawRoundedRect(4, 10, 56, 44, 12, 12)
    paint.setBrush(QColor("#ffffff"))
    paint.drawRoundedRect(14, 28, 24, 6, 3, 3)
    paint.drawRoundedRect(42, 28, 8, 6, 3, 3)
    paint.drawRoundedRect(14, 40, 36, 6, 3, 3)
    paint.end()
    return QIcon(picture)


def _tray(app):
    tray = QSystemTrayIcon(icon(), app)
    menu = QMenu()
    toggle = menu.addAction("")
    toggle.triggered.connect(app.toggle)
    styles = menu.addMenu(app.say("Style"))
    group = QActionGroup(styles)
    looks = {}
    for look, name in LOOKS:
        action = looks[look] = QAction(app.say(name), group, checkable=True)
        action.triggered.connect(lambda _=False, look=look: app.set("look", look))
        styles.addAction(action)
    menu.addAction(app.say("Save the transcript")).triggered.connect(app.save)
    menu.addSeparator()
    menu.addAction(app.say("Settings")).triggered.connect(app.settingsAsked)
    menu.addAction(app.say("Quit")).triggered.connect(app.quit)

    def update():
        toggle.setText(app.say("Turn off" if app.on else "Turn on"))
        looks[app.values["look"]].setChecked(True)
        tray.setToolTip(f"{app.say('Subtitles')}: {app.say('On' if app.on else 'Off')}")

    app.changed.connect(update)
    app.stateChanged.connect(update)
    update()
    click = QSystemTrayIcon.ActivationReason.Trigger
    if sys.platform != "darwin":  # there a click already opens the menu
        tray.activated.connect(lambda why: app.toggle() if why == click else None)
    tray.setContextMenu(menu)
    tray.menu = menu  # nobody else keeps it alive
    tray.show()
    return tray


def add_to_menu():
    """An entry in the applications menu of Linux, which opens the settings."""
    qt = QApplication.instance() or QApplication(["hushcaps"])
    base = Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local/share")
    picture = base / "icons/hicolor/64x64/apps/hushcaps.png"
    entry = base / "applications/hushcaps.desktop"
    for path in (picture, entry):
        path.parent.mkdir(parents=True, exist_ok=True)
    icon().pixmap(64, 64).save(str(picture))
    program = shutil.which("hushcaps") or sys.argv[0]
    entry.write_text(
        "[Desktop Entry]\nType=Application\nName=hushcaps\n"
        "Comment=Live subtitles of what the computer is playing\n"
        "Comment[es]=Subtítulos en vivo de lo que suena en el equipo\n"
        f'Exec="{program}" --settings\nIcon=hushcaps\n'
        "Categories=AudioVideo;Accessibility;\nTerminal=false\n",
        encoding="utf-8",
    )
    del qt
    print(entry)
    return 0


def _name():
    # One for each person and settings file
    who = os.environ.get("USER") or os.environ.get("USERNAME") or ""
    return f"hushcaps-{who}-{abs(hash_(str(config.path())))}"


def hash_(text):
    value = 0
    for c in text:
        value = (value * 31 + ord(c)) % 0xFFFFFFFF
    return value


def _call_running(name):
    socket = QLocalSocket()
    socket.connectToServer(name)
    if not socket.waitForConnected(300):
        return False
    socket.write(b"settings\n")
    socket.waitForBytesWritten(300)
    socket.disconnectFromServer()
    return True


def load(app):
    """The QML windows, with `app` within their reach."""
    engine = QQmlApplicationEngine()
    engine.setInitialProperties({"app": app})
    engine.load(QUrl.fromLocalFile(str(QML / "Windows.qml")))
    if not engine.rootObjects():
        raise RuntimeError("the windows could not be drawn")
    return engine


def run(args, settings=False):
    qt = QApplication.instance() or QApplication(["hushcaps"])
    qt.setApplicationName("hushcaps")
    qt.setApplicationDisplayName("hushcaps")
    qt.setDesktopFileName("hushcaps")
    qt.setQuitOnLastWindowClosed(False)
    qt.setWindowIcon(icon())

    name = _name()
    if _call_running(name):
        return 0  # one is enough: it has been asked to show its settings
    QLocalServer.removeServer(name)
    server = QLocalServer()
    server.setSocketOptions(QLocalServer.SocketOption.UserAccessOption)
    server.listen(name)

    app = App(args)
    app.watch()
    engine = load(app)
    server.newConnection.connect(
        lambda: (server.nextPendingConnection().close(), app.settingsAsked.emit())
    )
    tray = None
    if QSystemTrayIcon.isSystemTrayAvailable():
        tray = _tray(app)
        app.told.connect(lambda text: tray.showMessage("hushcaps", text, tray.icon(), 4000))
    # Without an icon to click, the settings are the only way in
    if settings or not tray:
        app.settingsAsked.emit()
    if not settings:
        app.start()
    # Ctrl+C: Python only finds out when it gets to run
    signal.signal(signal.SIGINT, lambda *_: app.quit())
    signal.signal(signal.SIGTERM, lambda *_: app.quit())
    pulse = QTimer(interval=400, timeout=lambda: None)
    pulse.start()
    code = qt.exec()
    app.stop()
    del engine
    return code
