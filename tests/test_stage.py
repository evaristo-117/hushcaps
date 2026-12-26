import os
import time

import pytest

from hushcaps import config

pytest.importorskip("PySide6.QtQuick")


def test_every_look_shows_the_line_after_any_other(monkeypatch):
    """With the song still: nothing else would put the line back in its place."""
    monkeypatch.setenv("QT_QPA_PLATFORM", os.environ.get("QT_QPA_PLATFORM", "offscreen"))
    from pathlib import Path

    from PySide6.QtCore import QPointF, QUrl
    from PySide6.QtQuick import QQuickView
    from PySide6.QtWidgets import QApplication

    qt = QApplication.instance() or QApplication([])
    view = QQuickView()
    view.setResizeMode(QQuickView.ResizeMode.SizeRootObjectToView)
    view.setSource(QUrl.fromLocalFile(str(Path(config.__file__).parent / "qml" / "Stage.qml")))
    assert not view.errors()
    view.resize(1280, 720)
    view.show()
    stage = view.rootObject()
    lines = [
        {"words": [[i * 3.0, "The"], [i * 3.0, "storm"]], "until": i * 3 + 3.0, "whole": True}
        for i in range(80)
    ]
    stage.song({"title": "Storm", "artist": "The Keepers", "lines": lines})
    stage.place(151, False)

    def sung(item):
        for child in item.childItems():
            if child.property("singing") and child.isVisible():
                yield child.mapToScene(QPointF(0, child.height() / 2)).y()
            else:
                yield from sung(child)

    for first in config.STAGES:
        for second in config.STAGES:
            for look in (first, second):
                stage.wear(look)
                end = time.monotonic() + 0.03
                while time.monotonic() < end:
                    qt.processEvents()
            where = list(sung(stage))
            assert len(where) == 1 and 100 < where[0] < 680, (first, second, where)
