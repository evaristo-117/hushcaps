# hushcaps

Live subtitles of **whatever your computer is playing**: a video, a call, a stream. For reading when you cannot listen.

*[Español](README.md)*

- **Private.** Everything happens on your computer. The sound is never sent or stored. [Why it does not go online](#why-it-does-not-go-online).
- **Light.** About 4% of one core (measured on a Ryzen 7 5800X) and some 300 MB of memory. No graphics card needed.
- **Readable.** Short lines that never change once shown, one to two seconds behind the voice.

## Install

You need Python 3.10 or newer. With [uv](https://docs.astral.sh/uv/) or [pipx](https://pipx.pypa.io/), download the project and install it from its folder:

```sh
git clone https://github.com/evaristo-117/hushcaps
cd hushcaps
uv tool install .     # or: pipx install .
```

The first run downloads the speech model (118 MB for Spanish, 55 MB for the others). After that it works offline.

## Use

```sh
hushcaps --lang en            # in the terminal; es (default), en, fr or de
hushcaps --window             # over everything, with a tray icon
hushcaps --settings           # the window of the settings
hushcaps --save talk.txt      # also writes it to a file
hushcaps --letters 30         # shorter lines, which come out sooner
hushcaps --file audio.wav     # transcribes a WAV
hushcaps --mic                # listens to the microphone
hushcaps --youtube            # uses the captions of YouTube if there are any (goes online)
hushcaps --youtube --translate  # and translates them on your computer if they are not in your language
```

The Spanish model also copes with English, so it suits videos that mix both.

## Why it does not go online

It has no need to: the speech model is on your disk and runs on your processor.

| Reason | What it means for you |
|---|---|
| Privacy | What your computer plays may be a call, a meeting or a class. It stays there. |
| No accounts, no fees | Nothing to sign up for, no price per minute, no key. |
| Always works | On a plane, on a bad connection, or if some service shuts down. |
| Steady delay | It does not depend on your connection or on a busy server. |
| You can check | The code is open. Unplug the network and it goes on the same. |

There are only three exceptions:

| When it connects | Where to | What it sends | How to avoid it |
|---|---|---|---|
| The first time with each language | GitHub, to download the model | Nothing of yours: it is a plain download | Copy the model folder from another computer |
| The first time you use `--translate` | Hugging Face, to download the translator | Nothing of yours: it is a plain download | Do not use the option: it is off by default |
| Only with `--youtube` | YouTube, to ask for the captions | Which video you are watching and your language. Never the sound | Do not use the option: it is off by default |

As with any connection, those sites see your IP address.

**There is no telemetry either**, neither ours nor from the libraries, and it is a rule of the project: if any diagnostic data were ever needed, it would stay on your computer. Details, and how it is checked, in [PRIVACY.md](PRIVACY.md#privacy).

## YouTube captions

With `--youtube`, videos that already have captions show those at their time, with no transcription delay and even with the player muted. If there are none, or something else is playing, it transcribes as usual.

- Linux only. It needs [`playerctl`](https://github.com/altdesktop/playerctl) and a browser that tells the address of the video; tested with Firefox.
- Install it with `uv tool install '.[youtube]'`, which adds [yt-dlp](https://github.com/yt-dlp/yt-dlp). YouTube changes often: if it stops working, try `uv tool upgrade hushcaps`.
- They come in the language of your system (`LANG`): written by somebody, automatic or, failing that, translated by YouTube, which often refuses to. If none of that is available, in the language of the video. `--lang` has no say.
- If the video stalls while loading, the captions may run ahead until it goes on.

### Translating them on your computer

With `--translate`, if there are no captions in your language they are translated right here, and the text is sent to nobody. For now, between English and Spanish.

- Install it with `uv tool install '.[youtube,translate]'`. The model is 80 MB, downloaded once for each direction.
- It starts where the video is: the first sentences come out in half a second. A 14-minute talk took 11 s with two threads and up to 175 MB of memory (Ryzen 7 5800X).
- It is rather literal and sometimes mixes up words with several meanings. The time of each translated word is approximate.
- It only translates YouTube captions, not what is transcribed from the sound.

## The window

`hushcaps --window` puts the subtitles over everything, without getting in the way of clicks, and an icon next to the clock to turn them on, change the style or open the settings. `--settings` opens the settings straight away. There are four styles: Lyrics, Cinema, Island and AI.

- Install it with `uv tool install '.[window]'` (on Linux, for instance, `'.[window,youtube,translate]'` to have it all). It adds PySide6, some 80 MB to download and 250 on disk.
- Without PySide6, `--window` opens a much simpler window.
- **Linux:** `hushcaps --add-to-menu` adds it to the applications menu. GNOME needs it, as it shows no icons next to the clock without an extension. On Wayland it uses X11 mode, because Wayland does not let a window choose its place or stay on top.
- Debian and Ubuntu may lack a package: `sudo apt install libxcb-cursor0`.

## Where it works

| System | What the computer plays | Needs | Status |
|---|---|---|---|
| Linux (PipeWire or PulseAudio) | Yes | `parec` or `pw-record` | Tested |
| Windows 10 and 11 | Yes | Nothing else | **Not tested on a real machine** |
| macOS | With a virtual device | [BlackHole](https://github.com/ExistentialAudio/BlackHole) | **Not tested on a real machine** |

**macOS** does not let programs record its output. Install BlackHole (`brew install blackhole-2ch`), create a multi-output device with your speakers and BlackHole in *Audio MIDI Setup*, and choose it as the output. `hushcaps` finds BlackHole by itself.

**For any other system or source**, hand it the sound yourself:

```sh
ffmpeg -i video.mp4 -f s16le -ac 1 -ar 16000 - | hushcaps --stdin
```

The simple window uses tkinter, a separate package on some Linux systems (`python3-tk`, `tk`).

## Settings

They live in one file, shared by the program and any interface that uses it: `~/.config/hushcaps/config.json` on Linux, `%APPDATA%\hushcaps\config.json` on Windows and `~/Library/Application Support/hushcaps/config.json` on macOS. What you type on the command line (`--lang en`) wins over it.

| Setting | Values | Default |
|---|---|---|
| `lang` | `es`, `en`, `fr`, `de` | `es` |
| `letters` | 20 to 100 | `44` |
| `youtube` | `true`, `false` | `false` |
| `translate` | `true`, `false` | `false` |
| `captions_lang` | `es`, `pt-BR`…, or empty for the system's | empty |
| `look` | `lyrics`, `cinema`, `island`, `ai` | `lyrics` |
| `glow`, the light of `ai` | `follow`, `dawn`, `arrive`, `outline` | `follow` |
| `size` | 0.6 to 1.6 | `1` |
| `position` | `bottom`, `top` | `bottom` |
| `margin` | pixels to the edge | `56` |

The last five are for `--window` and for other interfaces that use the same drawings (below).

## From another program

`hushcaps --json` writes one object per line (`state`, `line`, `source`, `error`) and takes orders on standard input: `save PATH`, answered with `{"saved": "PATH"}` (`null` if nothing has been said yet), and `quit`.

With YouTube captions every line also brings its `words`, as `[seconds left, word]`, and the `next` line. The animated styles are plain Qt Quick: `hushcaps --qml` tells where they are. Load `Captions.qml` and hand it every line with `line()`.

## Limits

- It gets names, acronyms and overlapping voices wrong. Do not make it your only source for anything important.
- It does not tell speakers apart, and it does not translate.
- When the language changes without a pause, it may miss a few words.

## Licences

The code is [MIT](LICENSE). The models are not included: they are the community models of [Kroko ASR](https://huggingface.co/Banafo/Kroko-ASR), under CC-BY-SA, as published by [sherpa-onnx](https://github.com/k2-fsa/sherpa-onnx) (Apache 2.0), which is also the engine. Those of translation are [OPUS-MT](https://github.com/Helsinki-NLP/Opus-MT), of the University of Helsinki (Apache 2.0), [converted](https://huggingface.co/manancode/opus-mt-en-es-ctranslate2-android) for [CTranslate2](https://github.com/OpenNMT/CTranslate2) (MIT). The recording in `tests/` is from [LibriVox](https://archive.org/details/fabulas_esopo_01_librivox), in the public domain.
