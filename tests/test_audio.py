import wave

import numpy as np
import pytest

from subtitula import audio


def test_file_of_any_rate_in_stereo(tmp_path):
    path = tmp_path / "x.wav"
    with wave.open(str(path), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(44100)
        w.writeframes(np.full((44100, 2), 16384, "<i2").tobytes())
    blocks = list(audio.from_file(path))
    assert sum(len(b) for b, _ in blocks) == 44100
    assert blocks[0][1] == 44100
    assert abs(blocks[0][0][0] - 0.5) < 1e-4


def test_not_a_wav(tmp_path):
    path = tmp_path / "x.wav"
    path.write_bytes(b"nothing of the sort")
    with pytest.raises(audio.AudioError):
        list(audio.from_file(path))
