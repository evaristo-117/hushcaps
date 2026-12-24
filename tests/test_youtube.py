from subtitula import youtube
from subtitula.youtube import Captions, Clock, pick, to_lines, video_id

ID = "abcdefghi-_"


def test_only_the_id_is_taken_from_the_address():
    assert video_id(f"https://www.youtube.com/watch?v={ID}&list=PL1&t=4") == ID
    assert video_id(f"https://www.youtube.com/watch?list=PL1&v={ID}") == ID
    assert video_id(f"https://www.youtube.com/shorts/{ID}") == ID
    assert not video_id(f"https://example.com/watch?v={ID}")
    assert not video_id(f"https://www.youtube.com.example.com/watch?v={ID}")
    assert not video_id("https://www.youtube.com/feed/history")


def fmt(url):
    return [{"ext": "vtt", "url": "no"}, {"ext": "json3", "url": url}]


def test_picks_the_language_of_the_video():
    auto = {"en": fmt("translated"), "ar-orig": fmt("dubbed"), "es-orig": fmt("auto")}
    assert pick({"automatic_captions": auto, "language": "es-US"}) == "auto"
    written = {"live_chat": fmt("chat"), "en": fmt("english"), "es-419": fmt("written")}
    assert pick({"automatic_captions": auto, "subtitles": written, "language": "es"}) == "written"
    assert pick({"subtitles": {"live_chat": fmt("chat")}}) is None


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
    lines = to_lines(data)
    assert " ".join(t for _, t in lines) == "Hola a todos. Hoy vamos Otra cosa"
    assert lines[0][0] == 1.0
    assert lines[-1] == (6.0, "Otra cosa")


def test_written_captions_keep_their_lines():
    segs = [{"utf8": "Buenos días\na todos"}]
    data = {"events": [{"tStartMs": 2000, "dDurationMs": 2000, "segs": segs}]}
    assert to_lines(data) == [(2.0, "Buenos días a todos")]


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
    captions.known = {ID: ([(1, "a"), (2, "b"), (3, "c"), (50, "d"), (51, "e")], 60)}
    clock = Clock()
    captions.current = (ID, clock)
    clock.now = lambda _: clock.pos
    said = []
    for clock.pos in (1.1, 1.5, 2.1, 1.9, 2.2, 3.1, 51.2, 51.4, 2.1):
        said.append(captions.due())
    assert said == [["a"], [], ["b"], [], [], ["c"], ["e"], [], ["b"]]
