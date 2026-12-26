import json

import pytest

from hushcaps import lyrics
from hushcaps.lyrics import (
    Lyrics,
    align,
    choose,
    from_lrc,
    from_ttml,
    guesses,
    is_song,
    look_for,
    same_artist,
    without_noise,
)
from hushcaps.youtube import Clock

TTML = """<tt xmlns="http://www.w3.org/ns/ttml" xmlns:ttm="http://www.w3.org/ns/ttml#metadata"><body><div>
<p begin="10.0" end="13.5" ttm:agent="v1"><span begin="10.0" end="10.5">The</span> <span begin="10.5" end="10.9">sto</span><span begin="10.9" end="11.4">rm</span> <span begin="11.4" end="13.0">came</span><span ttm:role="x-bg"><span begin="13.0" end="13.2">(oh</span> <span begin="13.2" end="13.5">oh)</span></span></p>
<p begin="1:02.5" end="1:04" ttm:agent="v2"><span begin="1:02.5" end="1:04">Nobody</span></p>
<p begin="70s" end="72s" ttm:agent="v1">On the coast</p>
</div></body></tt>"""
SONG = "https://music.youtube.com/watch?v=abcdefghi-_"
VIDEO = "https://www.youtube.com/watch?v=abcdefghi-_"


def text(line):
    return " ".join(w for _, w in line)


def test_apples_words_voices_and_chorus():
    a, b, c = from_ttml(TTML)
    assert list(a) == [(10.0, "The"), (10.5, "storm"), (11.4, "came")]
    assert (a.until, a.back, a.side, a.exact) == (13.0, "(oh oh)", 0, True)
    assert (b[0][0], b.side) == (62.5, 1)
    assert (text(c), c.exact, c.until) == ("On the coast", False, 72.0)


def test_no_entities():
    with pytest.raises(ValueError):
        from_ttml('<!DOCTYPE a [<!ENTITY b "c">]><tt/>')


def test_lines_of_an_lrc():
    a, b, c = from_lrc(
        "[ar:Someone]\n[00:10.50]The storm came\n[00:14.00]\n[00:20.00][01:20.00]Again"
    )
    assert (a[0], a.until, a.exact) == ((10.5, "The"), 13.5, False)
    assert (b[0][0], c[0][0]) == (20.0, 80.0)


def test_names():
    assert without_noise("Storm (Official Video) [4K]") == "Storm"
    assert without_noise("Storm (Live) ft. Somebody") == "Storm (Live)"
    assert guesses("The Keepers - Storm (Official Video)", "KeepersVEVO", True)[0] == (
        "Storm",
        "The Keepers",
    )
    assert guesses("Storm", "The Keepers - Topic", True) == [("Storm", "The Keepers")]
    assert same_artist("Los Fareros", "Fareros") and same_artist("TheKeepersVEVO", "The Keepers")
    assert not same_artist("Ana", "Anaconda")


def test_only_songs_are_asked_about():
    assert is_song("firefox", SONG, "Storm", "The Keepers", 200)
    assert is_song("spotify", "", "Storm", "The Keepers", 200)
    assert is_song("firefox", VIDEO, "The Keepers - Storm (Official Video)", "Some channel", 200)
    assert not is_song("firefox", VIDEO, "How to clean a lens", "Lighthouses", 200)
    assert not is_song("firefox", "https://bank.example", "Your account", "Bank", 200)
    assert not is_song("vlc", "file:///x.mp4", "holidays", "", 200)
    assert not is_song("spotify", "", "Episode 4", "A podcast", 3600)


def hit(title="Storm", artist="The Keepers", seconds=200, **more):
    return {"title": title, "artist": artist, "seconds": seconds, **more}


def test_the_same_recording():
    hits = [
        hit("Storm (Live)"),
        hit(artist="Others"),
        hit(seconds=260),
        hit(seconds=202),
        hit("Storms"),
    ]
    assert [round(off) for off, _ in choose(hits, "Storm", "The Keepers", 200)] == [2, 60]


def test_words_before_lines_and_the_second_place(monkeypatch):
    monkeypatch.setattr(
        lyrics, "_red", lambda t, a: [hit(isrc="A", seconds=200), hit(isrc="B", seconds=201)]
    )
    monkeypatch.setattr(lyrics, "_lib", lambda t, a: [hit(lrc="[00:01.00]From the other")])
    whole = '<tt><p begin="1" end="2">Only lines</p></tt>'
    monkeypatch.setattr(lyrics, "_get", lambda url: whole if "/A." in url else TTML)
    lines, off = look_for("Storm", "The Keepers", 200)
    assert lines[0].exact and off == 1

    def down(*_):
        raise OSError("down")

    monkeypatch.setattr(lyrics, "_red", down)
    assert text(look_for("Storm", "The Keepers", 200)[0][0]) == "From the other"
    monkeypatch.setattr(lyrics, "_lib", down)
    with pytest.raises(OSError):
        look_for("Storm", "The Keepers", 200)


def test_a_video_with_an_intro():
    words = [f"word{chr(97 + i % 26)}{chr(97 + i // 26)}" for i in range(60)]
    lines = [
        lyrics.Line((i * 2 + j * 0.4, w) for j, w in enumerate(words[i : i + 4]))
        for i in range(0, 60, 4)
    ]
    heard = [(at + 31.2, w) for line in lines for at, w in line]
    assert abs(align(lines, heard[::2]) - 31.2) < 0.2
    assert align(lines, [(i, "other") for i in range(50)]) is None


def test_told_and_moved(monkeypatch, tmp_path):
    monkeypatch.setenv("HUSHCAPS_CONFIG", str(tmp_path / "config.json"))
    monkeypatch.setattr(lyrics.shutil, "which", lambda _: "/bin/playerctl")
    monkeypatch.setattr(Lyrics, "_start", lambda self, *_: None)
    now = [100.0]
    monkeypatch.setattr(lyrics.time, "monotonic", lambda: now[0])
    x = Lyrics()
    key = "Storm", "The Keepers", 200, None
    clock = Clock()
    clock.heard(9.75001, 100.0)
    x.known, x.current, x.shown, x.held, x.place = (
        {key: (from_ttml(TTML), 200)},
        (key, clock),
        None,
        False,
        (key, clock),
    )
    song, at = x.events()
    assert song["song"]["title"] == "Storm" and at == {"at": 9.75, "running": True}
    json.dumps(song)
    now[0] = 101.0
    assert list(x.events()) == []  # it goes on as expected
    ((said, event),) = x.due()
    assert said == "The storm came" and event["until"] == 2.25
    assert event["words"][0] == [-0.75, "The"]
    assert x.move(0.5) == 0.5
    assert list(x.events()) == [{"at": 11.25, "running": True}]
    assert Lyrics().moved == x.moved  # remembered
    x.current = x.place = None
    assert list(x.events()) == [{"song": None}]
