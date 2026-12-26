"""The command line. `hushcaps --help` tells it all."""

import argparse
import json
import os
import signal
import sys
import threading
import time
from pathlib import Path

from . import __version__, audio, config, models


def _parser(saved):
    p = argparse.ArgumentParser(
        prog="hushcaps",
        description="Live subtitles of whatever your computer is playing. "
        "Everything happens on this computer: the sound is not sent or stored.",
    )
    p.add_argument("--version", action="version", version=__version__)
    p.add_argument("-l", "--lang", choices=sorted(models.SHA256), default=saved["lang"],
                   help="language of the voice (es if not told, which also copes with English)")  # fmt: skip
    p.add_argument("-s", "--save", metavar="FILE", help="also add the text to this file")
    p.add_argument("--threads", type=int, default=1, metavar="N",
                   help="processor threads; more is only needed on very slow machines")  # fmt: skip
    p.add_argument("--letters", type=int, choices=range(20, 101), metavar="N", default=saved["letters"],
                   help="length of a line, 20 to 100 (default: 44); shorter ones come out sooner")  # fmt: skip
    show = p.add_argument_group("how to show it").add_mutually_exclusive_group()
    show.add_argument(
        "-w", "--window", action="store_true", help="over everything, with a tray icon"
    )
    show.add_argument("--settings", action="store_true", help="open the window of the settings")
    show.add_argument("--json", action="store_true", help="JSON lines, for other programs")
    if sys.platform.startswith("linux"):
        p.add_argument("--add-to-menu", action="store_true",
                       help="add an entry to the applications menu, and exit")  # fmt: skip
    else:
        p.set_defaults(add_to_menu=False)
    src = p.add_argument_group("what to listen to").add_mutually_exclusive_group()
    src.add_argument("--mic", action="store_true", help="the microphone")
    src.add_argument("--device", metavar="NAME", help="one of --list-devices")
    src.add_argument("--file", metavar="WAV", help="a 16-bit WAV file")
    src.add_argument("--stdin", action="store_true", help="raw s16le mono samples at 16 kHz")
    p.add_argument("--realtime", action="store_true", help="play --file at its own pace")
    p.add_argument("--youtube", action=argparse.BooleanOptionalAction,
                   help="use the captions of the YouTube video that is playing, if it has them. "
                   "Goes online: it asks YouTube for them")  # fmt: skip
    p.add_argument("--lyrics", action=argparse.BooleanOptionalAction,
                   help="show the lyrics of the song that is playing, if somebody has them. "
                   "Goes online: it tells its title and artist to lrc.red and LRCLIB")  # fmt: skip
    p.add_argument("--only-lyrics", action="store_true",
                   help="as --lyrics, but without listening to anything else: it starts at once")  # fmt: skip
    p.add_argument("--captions-lang", metavar="LANG", default=saved["captions_lang"],
                   help="language of those captions, as in es or pt-BR (default: the system's)")  # fmt: skip
    p.add_argument("--translate", action=argparse.BooleanOptionalAction,
                   help="translate those captions on this computer if there are none in that "
                   "language (English and Spanish; downloads 80 MB once)")  # fmt: skip
    p.add_argument("--qml", action="store_true",
                   help="tell the folder of the Qt Quick files that draw the lines, and exit")  # fmt: skip
    p.add_argument("--list-devices", action="store_true", help="and exit")
    p.add_argument("--download", action="store_true", help="only download the model")
    return p


class Output:
    """Lines to the terminal, or JSON for whoever draws them."""

    def __init__(self, as_json, save):
        self.json = as_json
        self.close = lambda: None  # what to do before leaving at once
        self.move = lambda seconds: None  # the lyrics, earlier or later
        self.said = []
        self.file = open(save, "a", encoding="utf-8") if save else None
        self.shown = -1
        self.turn = threading.Lock()  # several threads tell things

    def tell(self, **event):
        if self.json:
            with self.turn:
                print(json.dumps(event, ensure_ascii=False), flush=True)

    def sing(self, lyrics):
        """The song, for whoever draws it whole."""
        try:
            while True:
                for event in lyrics.events():
                    self.tell(**event)
                time.sleep(0.05)
        except BrokenPipeError:
            os._exit(0)

    def line(self, text, **more):
        self.said.append(time.strftime("[%H:%M:%S] ") + text)
        if self.file:
            print(self.said[-1], file=self.file, flush=True)
        if self.json:
            self.tell(line=text, **more)
        else:
            print(text, flush=True)

    def progress(self, done, total):
        percent = done * 100 // total if total else 0
        if percent == self.shown:
            return
        self.shown = percent
        if self.json:
            self.tell(state="downloading", percent=percent)
        else:
            end = "\n" if percent == 100 else ""
            print(f"\rDownloading the model (only once)... {percent}%", end=end,
                  file=sys.stderr, flush=True)  # fmt: skip

    def obey(self):
        """With --json, orders come in on stdin: `save PATH`, `move SECONDS` (the
        lyrics of this song; more than 0 is earlier) and `quit`."""
        for order in sys.stdin or ():  # there may be none, without a console
            word, _, rest = order.strip().partition(" ")
            if word == "quit":
                self.close()
                os._exit(0)
            if word == "move":
                try:
                    self.tell(moved=self.move(float(rest)))
                except (ValueError, OSError) as e:
                    self.tell(problem=str(e))
            if word == "save" and rest:
                try:
                    if self.said:
                        path = Path(rest).expanduser()
                        path.parent.mkdir(parents=True, exist_ok=True)
                        path.write_text("\n".join(self.said) + "\n", encoding="utf-8")
                    self.tell(saved=rest if self.said else None)
                except OSError as e:
                    self.tell(error=str(e))


def _ready_to_translate(lang, progress):
    """Whether it can; going on without is better than not starting."""
    from .translate import available
    from .youtube import system_language

    if not available():
        print("hushcaps: --translate needs ctranslate2, see the README", file=sys.stderr)
        return False
    to = (lang or system_language()).split("-")[0]
    try:
        for pair in models.TRANSLATIONS:
            if pair[1] == to:
                models.translation(pair, progress)
    except (OSError, RuntimeError) as e:
        print(f"hushcaps: no translation: {e}", file=sys.stderr)
        return False
    return True


def _windows():
    """The good ones, or the simple one if PySide6 is not there."""
    try:
        from .app import run
    except ImportError as e:
        missing = str(e)
        from .window import run as simple

        def run(rest, settings=False):
            print(f"hushcaps: the settings and the styles need PySide6, see the README ({missing})",
                  file=sys.stderr)  # fmt: skip
            return 1 if settings else simple(rest)

    return run


def _ticks():
    while True:
        time.sleep(0.05)
        yield None, 0


def _source(args):
    if args.file:
        return audio.from_file(args.file, args.realtime)
    if args.stdin:
        return audio.from_stdin()
    return audio.listen(args.mic, args.device)


def main(argv=None):
    saved = config.load()
    parser = _parser(saved)
    args = parser.parse_args(argv)
    if args.youtube and (args.file or args.stdin or args.mic):
        parser.error("--youtube only goes with what the computer is playing")
    if args.youtube is None:
        args.youtube = saved["youtube"] and not (args.file or args.stdin or args.mic)
    if args.only_lyrics:
        args.lyrics = True
    if args.lyrics and (args.file or args.stdin or args.mic):
        parser.error("--lyrics only goes with what the computer is playing")
    if args.lyrics is None:
        args.lyrics = saved["lyrics"] and not (args.file or args.stdin or args.mic)
    if args.qml:
        print(Path(__file__).with_name("qml"))
        return 0
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")  # Windows terminals
    if args.add_to_menu:
        try:
            from .app import add_to_menu
        except ImportError as e:
            parser.error(f"--add-to-menu needs PySide6, see the README ({e})")
        return add_to_menu()
    if args.window or args.settings:
        run = _windows()

        rest = [a for a in (argv or sys.argv[1:]) if a not in ("-w", "--window", "--settings")]
        return run(rest, args.settings)
    if hasattr(signal, "SIGTERM"):
        signal.signal(signal.SIGTERM, lambda *_: sys.exit(0))  # closes the recorder too
    out = None
    try:
        if args.list_devices:
            print("\n".join(audio.devices()))
            return 0
        out = Output(args.json, args.save)
        folder = None if args.only_lyrics else models.get(args.lang, out.progress)
        if args.download:
            return 0
        if not args.only_lyrics:
            from .engine import Engine  # late: loading it takes a moment

        ready = []  # who may know what is being said, the best first
        if args.lyrics:
            from .lyrics import Lyrics

            lyrics = Lyrics(captions=args.youtube)
            out.move = lyrics.move
            ready.append(("lyrics", lyrics))
            if args.json:  # at once, without waiting for the model to load
                threading.Thread(target=out.sing, args=(lyrics,), daemon=True).start()
        if args.youtube and not args.only_lyrics:
            from .youtube import Captions  # it brings yt-dlp

            translate = saved["translate"] if args.translate is None else args.translate
            if translate:
                translate = _ready_to_translate(args.captions_lang, out.progress)
            captions = Captions(args.letters, lang=args.captions_lang, translate=translate)
            ready.append(("youtube", captions))
        out.close = lambda: [who.close() for _, who in ready]
        engine = None if args.only_lyrics else Engine(folder, args.threads, args.letters)
        out.tell(state="listening")
        if args.json and not args.stdin:
            threading.Thread(target=out.obey, daemon=True).start()
        elif not args.file and not args.stdin:
            print("Listening. Ctrl+C to stop.", file=sys.stderr)
        pace = "stopped"  # of what has its words known: playing, paused or stopped
        source = "sound"
        for block, rate in _ticks() if args.only_lyrics else _source(args):
            new, name, who = next(
                ((p, name, who) for name, who in ready if (p := who.pace()) != "stopped"),
                ("stopped", "sound", None),
            )
            if new != pace or (new == "playing" and name != source):
                if "playing" in (new, pace):
                    if engine:
                        engine.forget()
                    source = name if new == "playing" else "sound"
                    out.tell(source=source)
                if new != pace:
                    out.tell(state=new)
                pace = new
            if pace == "playing":
                for text, more in who.due():
                    out.line(text, **more)
                continue
            if not engine:
                continue
            for text in engine.feed(block, rate):
                out.line(text)
        for text in engine.finish():
            out.line(text)
    except KeyboardInterrupt:
        pass
    except BrokenPipeError:
        out.close()
        os._exit(0)  # whoever was reading has gone
    except (audio.AudioError, OSError, RuntimeError) as e:
        if out and args.json:
            out.tell(error=str(e))
        else:
            print(f"hushcaps: {e}", file=sys.stderr)
        return 1
    return 0
