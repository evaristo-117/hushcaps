"""Where the sound comes from.

Every source is a generator of (float32 mono samples, rate). Those that listen
to the computer give silence while nothing plays, so that the engine finds out
that somebody stopped talking.

  Linux    parec or pw-record (PulseAudio and PipeWire)
  Windows  WASAPI loopback, through the `soundcard` package
  macOS    has no way to record its own output without a driver: it needs a
           virtual device such as BlackHole, see the README
"""

import queue
import shutil
import subprocess
import sys
import threading
import time
import wave

import numpy as np

RATE = 16000
BLOCK = RATE // 10


class AudioError(RuntimeError):
    pass


def _pcm(data):
    return np.frombuffer(data, np.int16).astype(np.float32) / 32768


def from_file(path, realtime=False):
    """A 16-bit WAV file, of any rate and number of channels."""
    try:
        with wave.open(str(path)) as w:
            if w.getsampwidth() != 2:
                raise AudioError("only 16-bit WAV files are supported")
            rate, channels, start, given = w.getframerate(), w.getnchannels(), time.time(), 0
            while data := w.readframes(rate // 10):
                block = _pcm(data).reshape(-1, channels).mean(axis=1)
                given += len(block) / rate
                if realtime:
                    time.sleep(max(0, start + given - time.time()))
                yield block, rate
    except wave.Error as e:
        raise AudioError(f"{path}: {e}") from e


def from_stdin():
    """Raw 16-bit little-endian mono samples at 16 kHz."""
    while data := sys.stdin.buffer.read(BLOCK * 2):
        yield _pcm(data[: len(data) // 2 * 2]), RATE


def _run(command):
    try:
        return subprocess.run(command, capture_output=True, text=True, timeout=5).stdout.strip()
    except (OSError, subprocess.TimeoutExpired):
        return ""


def _command(mic, device):
    if shutil.which("parec"):
        name = device or ("@DEFAULT_SOURCE@" if mic else "@DEFAULT_MONITOR@")
        return ["parec", "-d", name, f"--rate={RATE}", "--channels=1", "--format=s16le",
                "--latency-msec=60", "--client-name=subtitula"]  # fmt: skip
    if shutil.which("pw-record"):
        command = ["pw-record", f"--rate={RATE}", "--channels=1", "--format=s16"]
        if "--raw" in _run(["pw-record", "--help"]):  # new ones add a file header without it
            command.append("--raw")
        if device and device.endswith(".monitor"):  # what an output is playing
            command += ["--target", device.removesuffix(".monitor")]
        elif device:
            command += ["--target", device]
        if not mic and (not device or device.endswith(".monitor")):
            command += ["-P", "{ stream.capture.sink = true }"]
        return command + ["-"]
    raise AudioError("parec (pulseaudio-utils, libpulse) or pw-record (pipewire) is needed")


def _linux(mic, device):
    command = _command(mic, device)
    follow = command[0] == "parec" and not device
    ask = ["pactl", "get-default-source" if mic else "get-default-sink"]
    failures = 0
    while True:
        now = _run(ask) if follow else ""
        process = subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        blocks = queue.Queue()

        def read(process=process, blocks=blocks):
            while data := process.stdout.read(BLOCK * 2):
                blocks.put(_pcm(data[: len(data) // 2 * 2]))
            blocks.put(None)

        threading.Thread(target=read, daemon=True).start()
        started = checked = time.time()
        idle = False
        try:
            while True:
                # An output with nothing playing may give no samples at all
                try:
                    block = blocks.get(timeout=0.1 if idle else 0.5)
                    idle = False
                except queue.Empty:
                    block = np.zeros(BLOCK if idle else RATE // 2, np.float32)
                    idle = True
                if block is None:
                    break
                yield block, RATE
                # Headphones plugged in: go where the sound goes
                if follow and time.time() - checked > 3:
                    checked = time.time()
                    if _run(ask) not in ("", now):
                        break
        finally:
            process.kill()
            process.wait()
        failures = failures + 1 if time.time() - started < 1 else 0
        if failures >= 5:
            raise AudioError("the sound could not be recorded: " + " ".join(command))
        time.sleep(0.2)


def _soundcard():
    try:
        import soundcard
    except Exception as e:  # it may also fail while looking for the sound system
        raise AudioError(f"the soundcard package does not work here: {e}") from e
    return soundcard


def _find(sc, mic, device):
    if device:
        return sc.get_microphone(device, include_loopback=True)
    if mic:
        return sc.default_microphone()
    if sys.platform == "darwin":
        for m in sc.all_microphones():
            if any(x in m.name.lower() for x in ("blackhole", "loopback", "soundflower")):
                return m
        raise AudioError(
            "macOS cannot record its own output. Install BlackHole (see the README), "
            "or use --mic, --stdin or --file"
        )
    return sc.get_microphone(sc.default_speaker().id, include_loopback=True)


def _portable(mic, device):
    # On this thread, always: Windows ties the sound to the thread that opened it
    sc = _soundcard()
    while True:
        source = _find(sc, mic, device)
        checked = time.time()
        with source.recorder(samplerate=RATE, blocksize=BLOCK) as recorder:
            while True:
                data = recorder.record(numframes=BLOCK)
                yield np.asarray(data, np.float32).mean(axis=1), RATE
                if not device and time.time() - checked > 3:
                    checked = time.time()
                    if _find(sc, mic, device).id != source.id:
                        break


def listen(mic=False, device=None):
    """What the computer is playing, or the microphone."""
    return (_linux if sys.platform.startswith("linux") else _portable)(mic, device)


def devices():
    if sys.platform.startswith("linux"):
        lines = _run(["pactl", "list", "short", "sources"]).splitlines()
        return [line.split("\t")[1] for line in lines if "\t" in line]
    return [m.name for m in _soundcard().all_microphones(include_loopback=True)]
