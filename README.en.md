# subtitula

Live subtitles of **whatever your computer is playing**: a video, a call, a stream. For reading when you cannot listen.

*[Español](README.md)*

- **Private.** Everything happens on your computer. The sound is never sent or stored.
- **Light.** About 4% of one core (measured on a Ryzen 7 5800X) and some 300 MB of memory. No graphics card needed.
- **Readable.** Short lines that never change once shown, one to two seconds behind the voice.

## Install

You need Python 3.10 or newer. With [uv](https://docs.astral.sh/uv/) or [pipx](https://pipx.pypa.io/), from the project folder:

```sh
uv tool install .     # or: pipx install .
```

The first run downloads the speech model (118 MB for Spanish, 55 MB for the others). After that it works offline.

## Use

```sh
subtitula --lang en            # in the terminal; es (default), en, fr or de
subtitula --window             # in a floating window
subtitula --save talk.txt      # also writes it to a file
subtitula --letters 30         # shorter lines, which come out sooner
subtitula --file audio.wav     # transcribes a WAV
subtitula --mic                # listens to the microphone
```

The Spanish model also copes with English, so it suits videos that mix both.

## Where it works

| System | What the computer plays | Needs | Status |
|---|---|---|---|
| Linux (PipeWire or PulseAudio) | Yes | `parec` or `pw-record` | Tested |
| Windows 10 and 11 | Yes | Nothing else | **Not tested on a real machine** |
| macOS | With a virtual device | [BlackHole](https://github.com/ExistentialAudio/BlackHole) | **Not tested on a real machine** |

**macOS** does not let programs record its output. Install BlackHole (`brew install blackhole-2ch`), create a multi-output device with your speakers and BlackHole in *Audio MIDI Setup*, and choose it as the output. `subtitula` finds BlackHole by itself.

**For any other system or source**, hand it the sound yourself:

```sh
ffmpeg -i video.mp4 -f s16le -ac 1 -ar 16000 - | subtitula --stdin
```

The window uses tkinter, a separate package on some Linux systems (`python3-tk`, `tk`). On Wayland, whether it stays on top is up to the desktop.

## From another program

`subtitula --json` writes one object per line (`state`, `line`, `error`) and takes orders on standard input: `save PATH`, answered with `{"saved": "PATH"}` (`null` if nothing has been said yet), and `quit`.

## Limits

- It gets names, acronyms and overlapping voices wrong. Do not make it your only source for anything important.
- It does not tell speakers apart, and it does not translate.
- When the language changes without a pause, it may miss a few words.

## Licences

The code is [MIT](LICENSE). The models are not included: they are the community models of [Kroko ASR](https://huggingface.co/Banafo/Kroko-ASR), under CC-BY-SA, as published by [sherpa-onnx](https://github.com/k2-fsa/sherpa-onnx) (Apache 2.0), which is also the engine. The recording in `tests/` is from [LibriVox](https://archive.org/details/fabulas_esopo_01_librivox), in the public domain.
