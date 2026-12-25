from hushcaps import youtube
from hushcaps.youtube import Captions, Clock, pick, system_language, to_groups, to_lines, video_id

ID = "abcdefghi-_"


def test_only_the_id_is_taken_from_the_address():
    assert video_id(f"https://www.youtube.com/watch?v={ID}&list=PL1&t=4") == ID
    assert video_id(f"https://www.youtube.com/watch?list=PL1&v={ID}") == ID
    assert video_id(f"https://www.youtube.com/shorts/{ID}") == ID
    assert not video_id(f"https://example.com/watch?v={ID}")
    assert not video_id(f"https://www.youtube.com.example.com/watch?v={ID}")
    assert not video_id("https://www.youtube.com/feed/history")


def said(lines):
    return [(x[0][0], " ".join(w for _, w in x)) for x in lines]


def fmt(url):
    return [{"ext": "vtt", "url": "no"}, {"ext": "json3", "url": url}]


def test_a_dubbed_video_uses_the_language_of_the_system():
    # A video in Portuguese, dubbed, with captions written in three languages
    written = {k: fmt(k) for k in ("live_chat", "en-US", "pt-BR", "es-US")}
    info = {"language": "pt-BR", "subtitles": written, "automatic_captions": {}}
    assert pick(info, "es-DO") == ["es-US", "pt-BR"]
    assert pick(info, "") == ["pt-BR"]


def test_automatic_ones_of_the_system_before_a_translation():
    auto = {"es": fmt("x?lang=ar&tlang=es"), "ar-orig": fmt("ar"), "es-orig": fmt("es")}
    assert pick({"language": "ar", "automatic_captions": auto}, "es-DO") == ["es", "ar"]


def test_translates_when_there_is_nothing_else():
    auto = {"es": fmt("x?lang=fr&tlang=es"), "fr-orig": fmt("x?lang=fr"), "en-orig": fmt("en")}
    info = {"language": "en", "automatic_captions": auto}
    assert pick(info, "es-DO") == ["en&tlang=es", "en"]


def test_same_country_first_and_nothing_at_all():
    written = {"es-419": fmt("latin"), "es-DO": fmt("here")}
    assert pick({"subtitles": written}, "es-DO")[0] == "here"
    assert pick({"subtitles": {"live_chat": fmt("chat")}}, "es-DO") == []


def test_system_language(monkeypatch):
    for name in ("LC_ALL", "LC_MESSAGES", "LANG"):
        monkeypatch.delenv(name, raising=False)
    assert system_language() == ""
    monkeypatch.setenv("LANG", "es_DO.UTF-8")
    assert system_language() == "es-DO"
    monkeypatch.setenv("LC_ALL", "C.UTF-8")
    assert system_language() == ""


def test_automatic_captions():
    words = [("Hola", 0), (" a", 300), (" todos.", 500), (" Hoy", 900), (" vamos", 1200)]
    data = {
        "events": [
            {"tStartMs": 0, "dDurationMs": 9000},
            {"tStartMs": 1000, "segs": [{"utf8": w, "tOffsetMs": t} for w, t in words]},
            {"tStartMs": 2500, "aAppend": 1, "segs": [{"utf8": "\n"}]},
            {"tStartMs": 6000, "segs": [{"utf8": "Otra"}, {"utf8": " cosa", "tOffsetMs": 200}]},
        ]
    }
    lines = said(to_lines(to_groups(data)))
    assert " ".join(t for _, t in lines) == "Hola a todos. Hoy vamos Otra cosa"
    assert lines[0][0] == 1.0
    assert lines[-1] == (6.0, "Otra cosa")


def test_written_captions_keep_their_lines():
    segs = [{"utf8": "Buenos días\na todos"}]
    data = {"events": [{"tStartMs": 2000, "dDurationMs": 2000, "segs": segs}]}
    assert said(to_lines(to_groups(data))) == [(2.0, "Buenos días a todos")]


def test_clock_finds_the_fraction_from_whole_seconds():
    clock = Clock()
    for i in range(15):
        clock.heard(float(int(10.7 + i * 0.2)), i * 0.2)
    assert abs(clock.now(3.0) - 13.7) < 0.2
    clock.heard(100.0, 4.0)  # a jump
    assert 100 <= clock.now(4.0) <= 101


def test_lines_come_once_and_a_jump_gives_only_the_current_one(monkeypatch):
    monkeypatch.setattr(youtube, "EARLY", 0)
    captions = Captions.__new__(Captions)
    captions.shown = None
    captions.known = {ID: ([[(1, "a")], [(2, "b")], [(3, "c")], [(50, "d")], [(51, "e")]], 60)}
    clock = Clock()
    captions.current = (ID, clock)
    clock.now = lambda _: clock.pos
    given = []
    for clock.pos in (1.1, 1.5, 2.1, 1.9, 2.2, 3.1, 51.2, 51.4, 2.1):
        given.append([text for text, _ in captions.due()])
    assert given == [["a"], [], ["b"], [], [], ["c"], ["e"], [], ["b"]]


def test_a_line_brings_its_words_and_the_next_one():
    lines = [[(10.0, "Hola"), (10.4, "a")], [(11.0, "todos")], [(30.0, "Lejos")]]
    assert Captions._event(lines, 0, 9.7) == (
        "Hola a",
        {"words": [[0.3, "Hola"], [0.7, "a"]], "next": "todos"},
    )
    assert "next" not in Captions._event(lines, 1, 11.0)[1]


def test_the_clock_waits_while_the_video_is_paused():
    clock = Clock()
    clock.heard(10.4, 0.0)
    clock.heard(11.0, 1.0, running=False)
    paused = clock.now(1.0)
    assert clock.now(500.0) == paused and abs(paused - 11.4) < 0.01
    clock.heard(11.0, 500.0)
    assert abs(clock.now(500.5) - paused - 0.5) < 0.01
    clock.heard(40.0, 501.0, running=False)  # moved while paused
    assert 40 <= clock.now(600.0) <= 41
