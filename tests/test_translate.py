import pytest

from subtitula import models
from subtitula.translate import Translator, available, is_note, sentences, spread


def timed(text, step=0.5):
    return [(i * step, w) for i, w in enumerate(text.split())]


def test_sentences_end_at_full_stops_and_silences():
    words = timed("So it was. Really good")
    assert [len(s) for s in sentences(words, 1.5)] == [3, 2]
    words[4] = (30.0, "good")
    assert [len(s) for s in sentences(words, 1.5)] == [3, 1, 1]


def test_without_full_stops_nothing_is_lost():
    words = timed("one two three four five six seven eight nine ten, eleven " * 9)
    found = sentences(words, 1.5)
    assert max(map(len, found)) <= 30
    assert [w for s in found for w in s] == words


def test_the_translation_gets_the_times_of_the_sentence():
    source = timed("one two three four")
    got = spread(source, "uno y dos y tres")
    assert [w for _, w in got] == "uno y dos y tres".split()
    times = [t for t, _ in got]
    assert times == sorted(times) and times[0] == 0 and times[-1] <= 1.5
    assert spread(source, "") == []


def test_notes_stay_as_they_are():
    assert is_note(timed("[Music]"))
    assert is_note(timed("♪ ♪"))
    assert not is_note(timed("(Laughter) And so"))


@pytest.mark.skipif(not available(), reason="needs ctranslate2")
def test_translates():
    translator = Translator(models.translation(("en", "es")))
    good, ends = translator(["The dog is in the house.", "Thank you very much."])
    assert "perro" in good and "casa" in good
    assert "gracias" in ends.lower()
