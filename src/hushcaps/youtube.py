"""The captions YouTube already has, shown at their time. Only with --youtube.

The browser tells the system which video is playing and where it is (MPRIS, read
with playerctl). With that, the captions are fetched once per video, and there is
nothing to transcribe. This is the only part that uses the internet while
hushcaps runs, and all it sends is the id of the video and the language wanted.
"""

import atexit
import json
import os
import re
import shutil
import subprocess
import sys
import threading
import time

from . import models
from .lines import ENOUGH, line_end
from .translate import Translator, is_note, sentences, spread

VIDEO = re.compile(
    r"https://(?:www\.|m\.|music\.)?youtube\.com/(?:watch\?(?:[^#]*&)?v=|shorts/|live/)"
    r"([\w-]{11})(?![\w-])"
)
GAP = 1.5  # seconds between two words that start a new line
EARLY = 0.3  # seconds a line comes before its first word
RETRY = (0, 4, 20)  # seconds before each try: now and then YouTube answers without them
FORMAT = "{{status}}\t{{position}}\t{{mpris:length}}\t{{xesam:url}}"


def video_id(url):
    found = VIDEO.match(url)
    return found and found[1]


def system_language():
    """As in "es-DO", or "" if the system does not say."""
    for name in ("LC_ALL", "LC_MESSAGES", "LANG"):
        value = os.environ.get(name, "").split(".")[0].split("@")[0]
        if value:
            return "" if value in ("C", "POSIX") else value.replace("_", "-")
    return ""


def pick(info, wanted):
    """Where the captions are, from the best to the last resort.

    In the language of the system (`wanted`): written by somebody, automatic, or
    translated by YouTube. If there is no way, in the language of the video.
    """
    written, auto = {}, {}
    for tracks, found in (("subtitles", written), ("automatic_captions", auto)):
        for key, formats in (info.get(tracks) or {}).items():
            url = next((f["url"] for f in formats or [] if f.get("ext") == "json3"), None)
            # The automatic ones come mixed with their translations
            if url and key != "live_chat" and "tlang=" not in url:
                found[key.removesuffix("-orig")] = url

    def best(tracks, lang):
        same = [k for k in tracks if lang and k.split("-")[0] == lang.split("-")[0]]
        same.sort(key=lambda k: k != lang)  # the same country first
        return [tracks[k] for k in same[:1]]

    original = info.get("language") or ""
    everything = [*written.values(), *auto.values()]
    own = best(written, original) + best(auto, original) or everything[:1]
    urls = best(written, wanted) + best(auto, wanted)
    if not urls and wanted:
        urls = [f"{url}&tlang={wanted.split('-')[0]}" for url in own[:1]]
    return list(dict.fromkeys(urls + own))


def to_groups(data):
    """YouTube's json3 into runs of (second, word) that go together."""
    groups, running = [], None
    for event in data.get("events", []):
        start = event.get("tStartMs", 0) / 1000
        segs = event.get("segs") or []
        if any("tOffsetMs" in s for s in segs) or event.get("aAppend"):
            # Automatic ones: every word has its time, and the events cut anywhere
            for seg in segs:
                at = start + seg.get("tOffsetMs", 0) / 1000
                for word in seg.get("utf8", "").split():
                    if running is None or at - running[-1][0] > GAP:
                        running = []
                        groups.append(running)
                    running.append((at, word))
        else:
            # Written ones: somebody already chose what goes together
            words = "".join(s.get("utf8", "") for s in segs).split()
            step = event.get("dDurationMs", 0) / 1000 / max(1, len(words))
            if words:
                groups.append([(start + i * step, w) for i, w in enumerate(words)])
                running = None
    return groups


def to_lines(groups, letters=ENOUGH):
    """Those runs into lines that fit, in order."""
    lines = []
    for group in groups:
        while group:
            n = line_end([w for _, w in group], len(group), True, letters)
            lines.append(group[:n])
            group = group[n:]
    return sorted(lines, key=lambda x: x[0])


def fetch(video, lang, translates=()):
    """(captions, seconds the video lasts, language to translate them from or
    None), or None if it has no captions. `translates` are the languages that can
    be translated here, which is better than asking YouTube to."""
    import yt_dlp

    class Quiet:
        def debug(self, _):
            pass

        info = warning = error = debug

    options = {
        "logger": Quiet(),
        "noplaylist": True,
        "skip_download": True,
        "ignore_no_formats_error": True,
        "socket_timeout": 15,
    }
    with yt_dlp.YoutubeDL(options) as ydl:
        info = ydl.extract_info("https://www.youtube.com/watch?v=" + video, download=False)
        urls = [] if info.get("is_live") else pick(info, lang)
        source = None
        if urls and "&tlang=" in urls[0]:  # there are none in the language wanted
            found = re.search(r"[?&]lang=([a-zA-Z]+)", urls[0])
            if found and found[1] in translates and len(urls) > 1:
                source = found[1]
                urls = urls[1:]
        for n, url in enumerate(urls, 1):
            try:
                data = json.loads(ydl.urlopen(url).read())
            except Exception:
                if n == len(urls):
                    raise
                continue  # translations are refused now and then
            if data.get("events"):
                return data, info.get("duration") or 0, source
    return None


class Clock:
    """Where the video is. Firefox only tells whole seconds, so in between it
    runs on its own and every answer just keeps it inside that second."""

    def __init__(self):
        self.at = self.when = None
        self.running = True

    def now(self, when):
        if self.at is None or not self.running:
            return self.at
        return self.at + when - self.when

    def heard(self, position, when, running=True):
        """Returns how much it had to be corrected."""
        guess = self.now(when)
        if position % 1 > 0.001:  # a player that tells it exactly
            low = high = position
        else:
            low, high = position, position + 1
        self.at = low if guess is None else min(max(guess, low), high)
        self.when = when
        self.running = running
        return 1.0 if guess is None else abs(self.at - guess)


class Captions:
    def __init__(self, letters=ENOUGH, player=None, lang="", translate=False):
        self.lang = lang or system_language()
        to = self.lang.split("-")[0]
        self.translates = [a for a, b in models.TRANSLATIONS if translate and b == to]
        self.one = threading.Lock()  # translation at a time
        for name, there in (("playerctl", shutil.which("playerctl")), ("yt-dlp", _has_yt_dlp())):
            if not there:
                raise RuntimeError(f"--youtube needs {name}, see the README")
        # They come with time to spare: there is no reason for very short lines
        self.letters = max(letters, ENOUGH)
        self._start(player, FORMAT)

    def _start(self, player, form):
        self.place = None  # (video, clock) of what is playing, with captions or not
        self.command = ["playerctl", *(["-p", player] if player else ["-a"])]
        self.command += ["metadata", "--format", form]
        self.known = {}  # video -> (lines, seconds) / None: it has none, or is on its way
        self.current = None  # (video, clock) of what is playing with captions
        self.shown = None  # (video, second) up to where lines were given
        self.held = False  # the video with captions is paused
        self.news = threading.Event()  # something started, paused or changed
        self.player = None  # who tells it
        atexit.register(self.close)
        threading.Thread(target=self._listen, daemon=True).start()
        threading.Thread(target=self._watch, daemon=True).start()

    def _ask(self):
        """(video, position, length, whether it runs) of the YouTube video that is
        playing or, if none is, of the one that was, now paused."""
        try:
            done = subprocess.run(self.command, capture_output=True, text=True, timeout=3)
        except (OSError, subprocess.TimeoutExpired):
            return None
        paused = None
        for row in done.stdout.splitlines():
            got = self._row(row)
            if not got:
                continue
            *found, status = got
            if status == "Playing":
                return *found, True
            if status == "Paused" and self.place and self.place[0] == found[0]:
                paused = paused or (*found, False)
        return paused

    def _row(self, row):
        """(video, position, length, status) of what a player says, if it is for us."""
        status, position, length, url = (row.split("\t") + [""] * 4)[:4]
        video = video_id(url)
        if not position.isdigit() or not video:
            return None
        return video, int(position) / 1e6, int(length or 0) / 1e6, status

    def _listen(self):
        """Knows of a pause at once, instead of when it next asks."""
        command = [*self.command[:-3], "--follow", "status"]
        while True:
            try:
                with subprocess.Popen(command, stdout=subprocess.PIPE,
                                      stderr=subprocess.DEVNULL) as player:  # fmt: skip
                    self.player = player
                    for _ in player.stdout:
                        self.news.set()
            except OSError:
                return
            time.sleep(5)

    def _get(self, video):
        why = "it has none"
        for wait in RETRY:
            time.sleep(wait)
            try:
                got = fetch(video, self.lang, self.translates)
                if got:
                    data, seconds, source = got
                    if source:
                        self._translate(video, to_groups(data), seconds, source)
                    else:
                        self.known[video] = to_lines(to_groups(data), self.letters), seconds
                    return
            except Exception as e:  # yt-dlp may fail in many ways; the sound is still there
                why = str(e)[:200]
        print(f"hushcaps: no YouTube captions for {video}: {why}", file=sys.stderr)

    def _translate(self, video, groups, seconds, source):
        """Sentence by sentence, first those about to be said."""
        left = sentences([word for group in groups for word in group], GAP)
        done = []
        with self.one:
            pair = source, self.lang.split("-")[0]
            translator = Translator(models.translation(pair))
            while left:
                place = self.place
                now = place[1].now(time.monotonic()) if place and place[0] == video else None
                n = next((i for i, s in enumerate(left) if s[-1][0] >= (now or 0) - 1), 0)
                some, left = left[n : n + 4], left[:n] + left[n + 4 :]
                texts = [" ".join(w for _, w in s) for s in some if not is_note(s)]
                texts = iter(translator(texts) if texts else [])
                done += [s if is_note(s) else spread(s, next(texts)) for s in some]
                # Every sentence starts a line, so the ones already out do not change
                self.known[video] = to_lines(done, self.letters), seconds

    def _watch(self):
        video, clock, settle = None, Clock(), 0
        while True:
            self.news.clear()
            playing = self._ask()
            when = time.monotonic()
            if not playing:
                video = self.current = self.place = None
                self.held = False
                self.news.wait(1)
                continue
            if playing[0] != video:
                video, clock, settle = playing[0], Clock(), when + 5
                if video not in self.known:
                    self.known[video] = None
                    threading.Thread(target=self._get, args=(video,), daemon=True).start()
            if clock.heard(playing[1], when, playing[3]) > 0.35:
                settle = when + 5
            self.place = video, clock
            lines, seconds = self.known[video] or (None, 0)
            # Another length means an advert is playing in its place
            advert = playing[2] and seconds and abs(playing[2] - seconds) > 3
            ours = lines and not advert
            if playing[3]:
                self.current = (video, clock) if ours else None
                self.held = False
            else:  # paused; at the very end there is nothing to go on with
                self.held = bool(ours and clock.now(when) < lines[-1][-1][0])
                self.current = None
            # Often at first, to find where the seconds change
            self.news.wait(0.2 if when < settle and playing[3] else 1)

    def close(self):
        if self.player:
            self.player.kill()

    def pace(self):
        if self.current:
            return "playing"
        return "paused" if self.held else "stopped"

    def _shift(self, video):
        """Seconds to add to where the player says it is."""
        return 0.0

    def due(self):
        """The lines whose time has come since the last call, as events: the line,
        its words with the seconds left for each, and the line after it."""
        current = self.current
        if not current:
            return []
        video, clock = current
        position = clock.now(time.monotonic()) + self._shift(video)
        now = position + EARLY
        lines = self.known[video][0]
        before = self.shown[1] if self.shown and self.shown[0] == video else None
        if before is None or not -1.5 < now - before < 3:
            # Just arrived, or jumped: only the line being said
            self.shown = (video, now)
            said = [i for i, x in enumerate(lines)
                    if x[0][0] <= now < max(x[0][0] + 4, getattr(x, "until", 0))][-1:]  # fmt: skip
            return [self._event(lines, i, position) for i in said]
        if now <= before:
            return []
        self.shown = (video, now)
        said = [i for i, x in enumerate(lines) if before < x[0][0] <= now]
        return [self._event(lines, i, position) for i in said]

    @staticmethod
    def _event(lines, i, position):
        words = lines[i]
        event = {"words": [[round(at - position, 2), word] for at, word in words]}
        if i + 1 < len(lines) and lines[i + 1][0][0] - words[-1][0] < 6:
            event["next"] = " ".join(word for _, word in lines[i + 1])
        return " ".join(word for _, word in words), event


def _has_yt_dlp():
    try:
        import yt_dlp  # noqa: F401
    except ImportError:
        return False
    return True
