"""The lyrics of the song that is playing, at their time. Only with --lyrics.

The player tells the system the title and the artist (MPRIS, read with playerctl).
With them the lyrics are looked for once per song: in lrc.red, which knows when
each word is sung, or else in LRCLIB, which knows when each line is. That is all
they are told. A video that does not look like a song is not asked about.
"""

import json
import re
import shutil
import sys
import time
import unicodedata
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path

from . import config
from .youtube import Captions, _has_yt_dlp, fetch, to_groups, video_id

RED = "https://lrc.red/"
LIB = "https://lrclib.net/api/search"
SAME = 3  # seconds two recordings may differ and still be the same one
CLOSE = 120  # and to be the same song with an intro, a longer end...
RETRY = (0, 5)
FORMAT = (
    "{{status}}\t{{position}}\t{{mpris:length}}\t{{xesam:url}}\t{{playerName}}\t"
    "{{xesam:artist}}\t{{xesam:title}}"
)
BROWSERS = (
    "firefox",
    "chrom",
    "brave",
    "edge",
    "opera",
    "vivaldi",
    "zen",
    "librewolf",
    "plasma-browser",
)

# What a video says about itself, which is not part of the name of the song
NOISE = re.compile(
    r"\b(official|oficial|video|videoclip|clip|audio|lyrics?|letra|visuali[sz]er|hd|hq|4k|m/?v|"
    r"remaster(ed|izado)?|explicit|prod|feat|ft|featuring|with|con)\b", re.IGNORECASE)  # fmt: skip
BRACKETS = re.compile(r"\s*[(\[][^)\]]*[)\]]")
GUESTS = re.compile(r"\s+(feat|ft|featuring)\b\.?.*$", re.IGNORECASE)
VERSIONS = set(
    "live vivo directo remix remixed mix acoustic acustico acustica unplugged instrumental karaoke "
    "cover demo sped slowed reverb nightcore extended orchestral acapella".split()
)
ARTISTS = re.compile(
    r"\s*(?:,|&|;|/|\+|\b(?:and|y|x|with|con|feat|ft|featuring)\b\.?)\s*", re.IGNORECASE
)
DASH = re.compile(r"\s+[-–—|]\s+")


def plain(text):
    """Lower case, without accents or signs: "ROSÉ!" is "rose"."""
    text = unicodedata.normalize("NFD", text)
    text = "".join(c for c in text if not unicodedata.combining(c)).lower()
    return " ".join(re.sub(r"[^\w]|_", " ", text).split())


def without_noise(title):
    title = BRACKETS.sub(lambda m: " " if NOISE.search(m[0]) else m[0], title)
    return " ".join(GUESTS.sub("", title).split())


def name(title):
    return plain(BRACKETS.sub(" ", DASH.split(title)[0])) or plain(title)


def version(title):
    return VERSIONS & set(plain(title).split())


def channel(text):
    """The artist a channel belongs to."""
    return re.sub(r"( - Topic|VEVO|\s+(Official|Oficial))$", "", text.strip(), flags=re.IGNORECASE)


def artists(text):
    return {plain(a).replace(" ", "") for a in ARTISTS.split(channel(text))} - {""}


def same_artist(one, other):
    """ "Los Enanitos Verdes" are "Enanitos Verdes", and "Juan Luis Guerra 4.40" too."""
    return any(a == b or (min(len(a), len(b)) > 5 and (a in b or b in a))
               for a in artists(one) for b in artists(other))  # fmt: skip


def guesses(title, artist, video):
    """The (title, artist) it may be. A video is often called "Artist - Song"."""
    clean, artist = without_noise(title), channel(artist)
    found = [(clean, artist)] if artist else []
    parts = DASH.split(clean, maxsplit=1)
    if video and len(parts) == 2:
        # Before the channel, whose name may be anybody's
        found = [(parts[1], parts[0]), *found, (parts[0], parts[1])]
    return found


def is_song(player, url, title, artist, seconds):
    """Whether to ask about it: nobody has to be told of the other videos."""
    if not title or not 40 <= seconds <= 1200:
        return False
    if "music.youtube.com/" in url or artist.endswith(" - Topic") or artist.endswith("VEVO"):
        return True
    if video_id(url):
        return bool(DASH.search(without_noise(title)))
    if any(b in player.lower() for b in BROWSERS):
        return "spotify.com" in url or "deezer.com" in url or "tidal.com" in url
    return bool(artist)


def choose(hits, title, artist, seconds, said=None):
    """The hits that are this song, as (seconds it differs, hit), the closest first."""
    good = []
    for hit in hits:
        if name(hit["title"]) != name(title) or version(hit["title"]) != version(said or title):
            continue
        off = abs((hit["seconds"] or 0) - seconds)
        if off <= CLOSE and same_artist(artist, hit["artist"]):
            good.append((off, hit))
    return sorted(good, key=lambda x: x[0])


class Line(list):
    """[(second, word)], as those of YouTube, and what only a song has."""

    until = 0.0  # when it stops being sung
    side = 0  # 1: the other voice of a duet
    back = ""  # what the chorus answers
    exact = True  # the time of each word is known, not only that of the line


def _seconds(text):
    """ "1:02.5", "62.5s" or "62.5" """
    total = 0.0
    for part in text.strip().rstrip("s").split(":"):
        total = total * 60 + float(part)
    return total


def from_ttml(text):
    """Apple's: <p> are lines and <span> syllables, together if nothing is between them."""
    if "<!DOCTYPE" in text or "<!ENTITY" in text:
        raise ValueError("not a plain TTML")
    root = ET.fromstring(text)

    def attr(node, wanted):
        return next((v for k, v in node.attrib.items() if k.split("}")[-1] == wanted), "")

    def syllables(node, back):
        """(begin, end, text) of the voice, or of the chorus; begin None: only text."""
        role = attr(node, "role")
        if role in ("x-translation", "x-roman") or (role == "x-bg") != back and role == "x-bg":
            return
        inner = [c for c in node if c.tag.split("}")[-1] == "span"]
        begin = node.get("begin")
        if not inner and begin and node.tag.split("}")[-1] == "span":
            yield _seconds(begin), _seconds(node.get("end") or begin), "".join(node.itertext())
            return
        yield None, None, node.text or ""
        for child in node:
            yield from syllables(child, back)
            yield None, None, child.tail or ""

    def words(parts):
        found, joined = [], False
        for begin, end, piece in parts:
            if begin is None:
                joined = joined and not piece[:1].isspace() and not piece.strip()
                continue
            if piece[:1].isspace():
                joined = False
            if joined and found:
                found[-1][1] = end
                found[-1][2] += piece.strip()
            elif piece.strip():
                found.append([begin, end, piece.strip()])
            joined = not piece[-1:].isspace()
        return found

    lines, first = [], None
    for p in root.iter():
        if p.tag.split("}")[-1] != "p" or not p.get("begin"):
            continue
        agent = attr(p, "agent")
        first = first or agent
        sung = words(syllables(p, False))
        chorus = [n for n in p.iter() if attr(n, "role") == "x-bg"]
        line = Line()
        if sung:
            line.extend((b, w) for b, _, w in sung)
        else:
            said = " ".join(t for b, _, t in syllables(p, False) if b is None).split()
            start = _seconds(p.get("begin"))
            line.extend((start, w) for w in said)
            line.exact = False
        for node in chorus:
            line.back += " " + " ".join("".join(node.itertext()).split())
        line.back = line.back.strip()
        if not line:
            if not line.back:
                continue
            line.extend((_seconds(p.get("begin")), w) for w in line.back.split())
            line.back = ""
        ends = [e for _, e, _ in sung] or [_seconds(p.get("end") or p.get("begin"))]
        line.until = max(ends[-1], line[-1][0])
        line.side = int(bool(agent and agent != first and attr(p, "agent") != "v1000"))
        lines.append(line)
    return sorted(lines, key=lambda x: x[0][0])


def from_lrc(text):
    """[mm:ss.xx] text. An empty one is where the voice stops."""
    marks = []
    for row in text.splitlines():
        stamps = re.match(r"((?:\[\d+:\d+(?:[.:]\d+)?\])+)(.*)", row.strip())
        if stamps:
            for m, s in re.findall(r"\[(\d+):(\d+(?:[.:]\d+)?)\]", stamps[1]):
                marks.append((int(m) * 60 + float(s.replace(":", ".")), stamps[2].strip(" ♪")))
    marks.sort(key=lambda x: x[0])
    lines = []
    for i, (at, said) in enumerate(marks):
        if not said:
            continue
        line = Line((at, w) for w in said.split())
        line.exact = False
        after = marks[i + 1][0] if i + 1 < len(marks) else at + 6
        # Without its end, a line stays for what it takes to sing it
        line.until = min(after, at + max(3.0, 0.7 * len(line)))
        lines.append(line)
    return lines


def _get(url, **query):
    if query:
        url += "?" + urllib.parse.urlencode(query)
    request = urllib.request.Request(url, headers={"User-Agent": "hushcaps"})
    with urllib.request.urlopen(request, timeout=10) as answer:
        return answer.read(4_000_000).decode("utf-8", "replace")


def _red(title, artist):
    found = json.loads(_get(RED + "search.json", q=f"{title} {artist}")).get("hits") or []
    return [{"title": h.get("title") or "", "artist": h.get("artist") or "",
             "seconds": h.get("duration"), "isrc": h["isrc"]}
            for h in found if re.fullmatch(r"[A-Z]{2}[A-Z0-9]{3}\d{7}", h.get("isrc") or "")]  # fmt: skip


def _lib(title, artist):
    first = next(iter(ARTISTS.split(artist)), artist)
    found = json.loads(_get(LIB, track_name=title, artist_name=first))
    return [{"title": h.get("trackName") or "", "artist": h.get("artistName") or "",
             "seconds": h.get("duration"), "lrc": h["syncedLyrics"]}
            for h in found if h.get("syncedLyrics")]  # fmt: skip


def look_for(title, artist, seconds, video=False):
    """(lines, seconds the recording differs) or None. Raises if nobody could be asked."""
    best, failed = None, None

    def better(lines, off):
        """First of the same recording, then with the time of each word."""
        rank = off > SAME, not any(x.exact for x in lines), off
        return lines and (best is None or rank < best[0]) and (rank, lines, off)

    for ask, read in (
        (_red, lambda h: from_ttml(_get(f"{RED}s/{h['isrc']}.ttml"))),
        (_lib, lambda h: from_lrc(h["lrc"])),
    ):
        for song, who in guesses(title, artist, video):
            try:
                hits = choose(ask(song, who), song, who, seconds, title)
            except (OSError, ValueError, KeyError) as e:
                failed = e
                continue
            for off, hit in hits[:3]:
                if best and best[2] <= SAME < off:
                    break
                try:
                    best = better(read(hit), off) or best
                except (OSError, ValueError, KeyError, ET.ParseError) as e:
                    failed = e
                if best and best[0][:2] == (False, False):
                    return best[1:]
            if hits:
                break  # the other guesses are other songs
        if best and best[2] <= SAME:
            break
    if best is None and failed:
        raise failed
    return best and best[1:]


def align(lines, heard):
    """Seconds from the lyrics to the video, by the words both have, or None.
    `heard` are the (second, word) of its captions."""
    places = {}
    for at, word in heard:
        places.setdefault(plain(word), []).append(at)
    votes = Counter()
    for line in lines:
        for at, word in line[:1] if not line.exact else line:
            key = plain(word)
            if len(key) > 2 and len(places.get(key, ())) < 40:
                votes.update({round((other - at) * 4) for other in places.get(key, ())})
    if not votes:
        return None
    score = {k: votes[k - 1] + votes[k] + votes[k + 1] for k in votes}
    top = max(score, key=score.get)
    rest = max((v for k, v in score.items() if abs(k - top) > 4), default=0)
    if score[top] < 8 or score[top] < 1.5 * rest:
        return None
    near = [k * votes[k] for k in (top - 1, top, top + 1)]
    return sum(near) / score[top] / 4


class Lyrics(Captions):
    """As the captions of YouTube, but of songs and from whatever plays them."""

    def __init__(self, player=None, captions=False):
        if not shutil.which("playerctl"):
            raise RuntimeError("--lyrics needs playerctl, see the README")
        self.captions = captions and _has_yt_dlp()  # may ask YouTube, to align with them
        self.told = []  # what whoever draws the whole song has to know
        self.song = None
        self.at = None
        self.moved = _load_moved()
        self._start(player, FORMAT)

    def _row(self, row):
        status, position, length, url, player, artist, title = (row.split("\t") + [""] * 7)[:7]
        seconds = int(length) / 1e6 if length.isdigit() else 0
        if not position.isdigit() or not is_song(player, url, title, artist, seconds):
            return None
        key = title, artist, round(seconds), video_id(url)
        return key, int(position) / 1e6, seconds, status

    def _get(self, key):
        title, artist, seconds, video = key
        why = "nobody has them"
        for wait in RETRY:
            time.sleep(wait)
            try:
                got = look_for(title, artist, seconds, bool(video))
                if got and got[1] > SAME:
                    got = self._aligned(got[0], video)
                    why = "they are of another recording"
                if got:
                    self.known[key] = got[0], seconds
                    self.news.set()
                    return
                break
            except (OSError, ValueError, KeyError) as e:
                why = str(e)[:200]
        print(f"hushcaps: no lyrics for {title!r}: {why}", file=sys.stderr)

    def _aligned(self, lines, video):
        if not (video and self.captions):
            return None
        try:
            got = fetch(video, "")
        except Exception:  # as with the captions, yt-dlp may fail in many ways
            return None
        shift = got and align(lines, [w for group in to_groups(got[0]) for w in group])
        if shift is None or got is None:
            return None
        return [_shifted(line, shift) for line in lines], 0

    # Earlier or later, remembered for each song

    def _shift(self, key):
        return self.moved.get(_id(key), 0.0)

    def move(self, seconds):
        """Returns by how much this song is moved now, or None if there is none."""
        current = self.current or (self.held and self.place)
        if not current:
            return None
        key = current[0]
        new = round(max(-30.0, min(30.0, self._shift(key) + seconds)), 2)
        self.moved.pop(_id(key), None)
        if new:
            self.moved[_id(key)] = new
        _save_moved(self.moved)
        self.at = None  # tell it again
        return new

    def events(self):
        """What the whole song needs: its lines once, and where it is now and then."""
        now = time.monotonic()
        current = self.current or (self.place if self.held else None)
        key = current[0] if current else None
        if key != self.song:
            self.song, self.at = key, None
            if key is None:
                yield {"song": None}
            else:
                title, artist = _shown(key)
                yield {"song": {"title": title, "artist": artist,
                                "lines": [_drawn(x) for x in self.known[key][0]]}}  # fmt: skip
        if not current:
            return
        position, running = current[1].now(now) + self._shift(key), current[1].running
        guess = self.at and (self.at[0] + (now - self.at[1] if self.at[2] else 0))
        if not self.at or self.at[2] != running or abs(position - guess) > 0.12:
            self.at = position, now, running
            yield {"at": round(position, 2), "running": running}

    @staticmethod
    def _event(lines, i, position):
        text, event = Captions._event(lines, i, position)
        event["until"] = round(lines[i].until - position, 2)
        return text, event


def _shifted(line, by):
    new = Line((at + by, w) for at, w in line)
    new.until, new.side, new.back, new.exact = line.until + by, line.side, line.back, line.exact
    return new


def _shown(key):
    title, artist = without_noise(key[0]), channel(key[1])
    parts = DASH.split(title, maxsplit=1)
    if key[3] and len(parts) == 2 and same_artist(parts[0], artist):
        return parts[1], parts[0]
    return title, artist


def _drawn(line):
    drawn = {"words": [[round(at, 2), w] for at, w in line], "until": round(line.until, 2)}
    for what in ("side", "back"):
        if getattr(line, what):
            drawn[what] = getattr(line, what)
    if not line.exact:
        drawn["whole"] = True
    return drawn


def _id(key):
    return f"{plain(key[1])}|{plain(without_noise(key[0]))}|{key[2]}"


def _moved_file():
    return Path(config.path()).with_name("lyrics.json")


def _load_moved():
    try:
        saved = json.loads(_moved_file().read_text(encoding="utf-8"))
        return {k: float(v) for k, v in saved.items()}
    except (OSError, ValueError, AttributeError, TypeError):
        return {}


def _save_moved(moved):
    file = _moved_file()
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_text(json.dumps(moved, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
