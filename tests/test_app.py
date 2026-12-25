"""The windows, without a screen."""

import json
import os
import sys

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
pytest.importorskip("PySide6.QtWidgets")

from PySide6.QtCore import QtMsgType, QUrl, qInstallMessageHandler  # noqa: E402
from PySide6.QtQuick import QQuickView  # noqa: E402
from PySide6.QtTest import QTest  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

from hushcaps import app as windows  # noqa: E402
from hushcaps import config, texts  # noqa: E402


@pytest.fixture
def app(monkeypatch, tmp_path):
    monkeypatch.setenv("HUSHCAPS_CONFIG", str(tmp_path / "deep" / "config.json"))
    QApplication.instance() or QApplication(["test"])
    complaints = []

    def hear(kind, context, text):
        if kind != QtMsgType.QtDebugMsg and ".qml" in text + str(context.file):
            complaints.append(text)

    before = qInstallMessageHandler(hear)
    made = windows.App()
    made.engine = windows.load(made)
    yield made
    made.stop()
    made.engine.deleteLater()
    QTest.qWait(50)
    qInstallMessageHandler(before)
    assert complaints == []


def shown():
    return "".join(w.title() + "," for w in QApplication.topLevelWindows() if w.isVisible())


def test_every_look_is_drawn(app):
    app.settingsAsked.emit()
    assert "Settings" in shown() or "Ajustes" in shown()
    words = [[0.0, "Hello"], [0.1, "there"]]
    for look, _ in windows.LOOKS:
        app.set("look", look)
        for glow in ("follow", "dawn", "arrive", "outline"):
            app.set("glow", glow)
        app.line.emit(json.dumps({"line": "Hello there", "words": words, "next": "And more"}))
        app.line.emit(json.dumps({"line": "Without its times"}))
        QTest.qWait(120)
    assert "hushcaps," in shown()


def test_changes_are_saved_and_wrong_ones_are_not(app):
    config.path().parent.mkdir()
    config.path().write_text('{"mine": 1}')
    app.set("margin", 80.4)
    app.set("look", "nonsense")
    QTest.qWait(400)
    saved = json.loads(config.path().read_text())
    assert (saved["margin"], saved["look"], saved["mine"]) == (80, "lyrics", 1)


def test_hears_of_changes_made_elsewhere(app):
    config.save(config.load())
    app.watch()
    config.save({**config.load(), "look": "ai"})
    for _ in range(40):
        QTest.qWait(50)
        if app.values["look"] == "ai":
            break
    assert app.values["look"] == "ai"


def test_everything_said_in_the_windows_is_in_spanish():
    import re

    source = "".join((windows.QML / n).read_text(encoding="utf-8") for n in ("Settings.qml",))
    source += (windows.QML.parent / "app.py").read_text(encoding="utf-8")
    said = set(re.findall(r"""(?:win\.t|[.]say)\(["']([^"']+)["']\)""", source))
    assert len(said) > 20
    assert said - set(texts.SPANISH) == set()


@pytest.mark.skipif(not sys.platform.startswith("linux"), reason="a menu of Linux")
def test_the_menu_entry(monkeypatch, tmp_path, capsys):
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path))
    assert windows.add_to_menu() == 0
    text = (tmp_path / "applications/hushcaps.desktop").read_text()
    assert "--settings" in text and "Icon=hushcaps" in text
    assert (tmp_path / "icons/hicolor/64x64/apps/hushcaps.png").stat().st_size > 100


def test_a_second_one_only_calls_the_first(app):
    server = windows.QLocalServer()
    name = f"hushcaps-test-{os.getpid()}"
    assert not windows._call_running(name)
    assert server.listen(name)
    assert windows._call_running(name)
    server.close()


def test_a_pause_stops_the_words_and_then_they_go_on(app):
    view = QQuickView(QUrl.fromLocalFile(str(windows.QML / "Captions.qml")))
    view.show()
    drawn = view.rootObject()
    words = [[0.1 + i * 0.3, "word"] for i in range(10)]
    drawn.line({"line": "word " * 10, "words": words})
    QTest.qWait(700)
    drawn.pace("paused")
    at = drawn.property("t")
    assert 0.3 < at - (drawn.property("until") - 3.1) < 2
    QTest.qWait(700)
    assert drawn.property("calm") == 0  # a short pause does not make it blink
    QTest.qWait(3300)  # the line would be over by now
    assert drawn.property("t") == at and drawn.property("calm") == 2
    drawn.pace("playing")
    QTest.qWait(400)
    assert 0.2 < drawn.property("t") - at < 0.9 and drawn.property("calm") == 0
    drawn.pace("stopped")
    assert drawn.property("calm") == 2
    view.close()
