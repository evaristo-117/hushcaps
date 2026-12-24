from subtitula.lines import line_end, most


def cut(text, last=False):
    words = text.split()
    n = line_end(words, len(words) if last else len(words) - 1, last)
    return " ".join(words[:n])


def test_waits_for_more():
    assert cut("Desde entonces") == ""


def test_ends_at_a_full_stop():
    assert cut("Se fue a su casa. Y luego") == "Se fue a su casa."


def test_short_clause_does_not_end_a_line():
    assert cut("Bueno, vamos a") == ""


def test_does_not_end_in_a_leaning_word():
    line = cut("el escarabajo observaba los lugares donde el águila ponía sus huevos cada día")
    assert line and line.split()[-1] not in ("el", "los", "donde", "sus")


def test_last_gives_everything_that_fits():
    assert cut("los tiraba a tierra", last=True) == "los tiraba a tierra"


def test_never_too_long_and_loses_nothing():
    words = ("palabra larguísima de prueba sin ningún signo " * 12).split()
    seen = []
    while words:
        n = line_end(words, len(words), last=True)
        assert n > 0
        assert len(" ".join(words[:n])) <= most()
        seen += words[:n]
        words = words[n:]
    assert len(seen) == 12 * 7


def test_a_word_longer_than_a_line_still_goes_out():
    assert line_end(["a" * 100, "b"], 1) == 1


def test_short_lines():
    words = "el escarabajo observaba los lugares donde el águila".split()
    n = line_end(words, len(words) - 1, enough=30)
    assert " ".join(words[:n]) == "el escarabajo observaba los lugares"


def test_nothing():
    assert line_end([], 0, last=True) == 0
