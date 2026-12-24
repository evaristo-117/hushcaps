"""With the real model: it is downloaded the first time."""

import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

from subtitula import models
from subtitula.engine import RATE, Engine

VOICE = Path(__file__).with_name("es.wav")


@pytest.fixture(scope="module")
def folder():
    return models.get("es")


def test_voice(folder):
    done = subprocess.run(
        [sys.executable, "-m", "subtitula", "--json", "--file", str(VOICE)],
        capture_output=True, encoding="utf-8", timeout=120, stdin=subprocess.DEVNULL,
    )  # fmt: skip
    assert done.returncode == 0, done.stderr
    events = [json.loads(x) for x in done.stdout.splitlines()]
    assert {"state": "listening"} in events
    text = " ".join(e["line"] for e in events if "line" in e).lower()
    for word in ("escarabajo", "águila", "despreciando", "liebre", "presencia"):
        assert word in text


def test_silence_and_a_tone_say_nothing(folder):
    engine = Engine(folder)
    tone = 0.3 * np.sin(2 * np.pi * 440 * np.arange(RATE * 5) / RATE)
    sound = np.concatenate([np.zeros(RATE * 5), tone]).astype(np.float32)
    lines = []
    for i in range(0, len(sound), RATE // 10):
        lines += engine.feed(sound[i : i + RATE // 10])
    assert lines + engine.finish() == []


def test_wakes_up_after_a_long_silence(folder):
    from subtitula.audio import from_file

    engine = Engine(folder)
    for _ in range(200):
        engine.feed(np.zeros(RATE // 10, np.float32))
    lines = []
    for block, rate in from_file(VOICE):
        lines += engine.feed(block, rate)
    assert "escarabajo" in " ".join(lines + engine.finish())
