"""The command line. `subtitula --help` tells it all."""

import argparse
import json
import os
import signal
import sys
import threading
import time
from pathlib import Path

from . import __version__, audio, models
from .lines import ENOUGH


def _parser():
    p = argparse.ArgumentParser(
        prog="subtitula",
        description="Live subtitles of whatever your computer is playing. "
        "Everything happens on this computer: the sound is not sent or stored.",
    )
    p.add_argument("--version", action="version", version=__version__)
    p.add_argument("-l", "--lang", choices=sorted(models.SHA256), default="es",
                   help="language of the voice (default: es, which also copes with English)")  # fmt: skip
    p.add_argument("-s", "--save", metavar="FILE", help="also add the text to this file")
    p.add_argument("--threads", type=int, default=1, metavar="N",
                   help="processor threads; more is only needed on very slow machines")  # fmt: skip
    p.add_argument(
        "--letters",
        type=int,
        default=ENOUGH,
        metavar="N",
        choices=range(20, 101),
        help=f"length of a line, 20 to 100 (default: {ENOUGH}); shorter ones come out sooner",
    )
    show = p.add_argument_group("how to show it").add_mutually_exclusive_group()
    show.add_argument("-w", "--window", action="store_true", help="in a floating window")
    show.add_argument("--json", action="store_true", help="JSON lines, for other programs")
    src = p.add_argument_group("what to listen to").add_mutually_exclusive_group()
    src.add_argument("--mic", action="store_true", help="the microphone")
    src.add_argument("--device", metavar="NAME", help="one of --list-devices")
    src.add_argument("--file", metavar="WAV", help="a 16-bit WAV file")
    src.add_argument("--stdin", action="store_true", help="raw s16le mono samples at 16 kHz")
    p.add_argument("--realtime", action="store_true", help="play --file at its own pace")
    p.add_argument(
        "--youtube",
        action="store_true",
        help="use the captions of the YouTube video that is playing, if it has them. "
        "Asks YouTube for them: it is the only option that uses the internet",
    )
    p.add_argument("--list-devices", action="store_true", help="and exit")
    p.add_argument("--download", action="store_true", help="only download the model")
    return p


class Output:
    """Lines to the terminal, or JSON for whoever draws them."""

    def __init__(self, as_json, save):
        self.json = as_json
        self.said = []
        self.file = open(save, "a", encoding="utf-8") if save else None
        self.shown = -1

    def tell(self, **event):
        if self.json:
            print(json.dumps(event, ensure_ascii=False), flush=True)

    def line(self, text):
        self.said.append(time.strftime("[%H:%M:%S] ") + text)
        if self.file:
            print(self.said[-1], file=self.file, flush=True)
        if self.json:
            self.tell(line=text)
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
        """With --json, orders come in on stdin: `save PATH` and `quit`."""
        for order in sys.stdin or ():  # there may be none, without a console
            word, _, rest = order.strip().partition(" ")
            if word == "quit":
                os._exit(0)
            if word == "save" and rest:
                try:
                    if self.said:
                        path = Path(rest).expanduser()
                        path.parent.mkdir(parents=True, exist_ok=True)
                        path.write_text("\n".join(self.said) + "\n", encoding="utf-8")
                    self.tell(saved=rest if self.said else None)
                except OSError as e:
                    self.tell(error=str(e))


def _source(args):
    if args.file:
        return audio.from_file(args.file, args.realtime)
    if args.stdin:
        return audio.from_stdin()
    return audio.listen(args.mic, args.device)


def main(argv=None):
    parser = _parser()
    args = parser.parse_args(argv)
    if args.youtube and (args.file or args.stdin or args.mic):
        parser.error("--youtube only goes with what the computer is playing")
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")  # Windows terminals
    if args.window:
        from .window import run

        return run([a for a in (argv or sys.argv[1:]) if a not in ("-w", "--window")])
    if hasattr(signal, "SIGTERM"):
        signal.signal(signal.SIGTERM, lambda *_: sys.exit(0))  # closes the recorder too
    out = None
    try:
        if args.list_devices:
            print("\n".join(audio.devices()))
            return 0
        out = Output(args.json, args.save)
        folder = models.get(args.lang, out.progress)
        if args.download:
            return 0
        from .engine import Engine  # late: loading it takes a moment

        captions = None
        if args.youtube:
            from .youtube import Captions

            captions = Captions(args.letters)
        engine = Engine(folder, args.threads, args.letters)
        out.tell(state="listening")
        if args.json and not args.stdin:
            threading.Thread(target=out.obey, daemon=True).start()
        elif not args.file and not args.stdin:
            print("Listening. Ctrl+C to stop.", file=sys.stderr)
        reading = False
        for block, rate in _source(args):
            if captions and captions.active() != reading:
                reading = not reading
                engine.forget()
                out.tell(source="youtube" if reading else "sound")
            if reading:
                for text in captions.due():
                    out.line(text)
                continue
            for text in engine.feed(block, rate):
                out.line(text)
        for text in engine.finish():
            out.line(text)
    except KeyboardInterrupt:
        pass
    except BrokenPipeError:
        os._exit(0)  # whoever was reading has gone
    except (audio.AudioError, OSError, RuntimeError) as e:
        if out and args.json:
            out.tell(error=str(e))
        else:
            print(f"subtitula: {e}", file=sys.stderr)
        return 1
    return 0
