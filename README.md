# hushcaps

Live subtitles of **whatever your computer is playing**: a video, a call, a stream. For reading when you cannot listen.

*[Español](README.es.md)*

![The four styles, lighting up each word: Lyrics, Cinema, Island and AI](docs/styles.gif)

- **Private.** Everything happens on your computer. The sound is never sent or stored. [Why it does not go online](#why-it-does-not-go-online).
- **Light.** About 4% of one core (measured on a Ryzen 7 5800X) and some 300 MB of memory. No graphics card needed.
- **Readable.** Short lines that never change once shown, one to two seconds behind the voice.

## What it can do

| | What | Where |
|---|---|---|
| **Listen** | To anything the computer plays, the microphone, a WAV file or sound from another program | Linux, Windows; macOS with a virtual device |
| **Understand** | Spanish, English, French and German. The Spanish model also copes with English, for videos that mix both | All |
| **Show** | In the terminal, or over everything with [four animated styles](#the-window) | All |
| **Use YouTube's captions** | If the video has them: no delay, each word at its time, even with the player muted | Linux, optional |
| **Translate** | Those captions, between English and Spanish, [on your computer](#translating-them-on-your-computer) | Linux, optional |
| **Save** | The transcript, as it goes (`--save`) or when you ask | All |
| **Be adjusted** | Line length, style, light, size and position, in a window or a file | All |
| **Work with others** | [JSON lines](#from-another-program) and the Qt Quick drawings, for your own desktop or program | All |

Windows and macOS pass the automatic tests, but [nobody has tried them on a real machine yet](#where-it-works). What it does not do is in [Limits](#limits).

## Install

You need Python 3.10 or newer and [uv](https://docs.astral.sh/uv/). With the window and its styles:

```sh
uv tool install 'hushcaps[window] @ git+https://github.com/evaristo-117/hushcaps'
```

On Linux, with everything:

```sh
uv tool install 'hushcaps[window,youtube,translate] @ git+https://github.com/evaristo-117/hushcaps'
```

| Part | What it adds | Takes |
|---|---|---|
| *(none)* | The terminal, the JSON and a simple window | |
| `window` | The styles, the settings and the tray icon | 80 MB to download, 250 on disk |
| `youtube` | The captions of YouTube | A few MB |
| `translate` | The translation of those captions | The library, and 80 MB for each direction |

The first run downloads the speech model (118 MB for Spanish, 55 MB for the others). After that it works offline.

## Use

```sh
hushcaps                      # in the terminal
hushcaps --lang en            # es (default), en, fr or de
hushcaps --window             # over everything, with a tray icon
hushcaps --settings           # the window of the settings
hushcaps --save talk.txt      # also writes it to a file
hushcaps --letters 30         # shorter lines, which come out sooner
hushcaps --file audio.wav     # transcribes a WAV
hushcaps --mic                # listens to the microphone
hushcaps --youtube            # uses the captions of YouTube if there are any (goes online)
hushcaps --youtube --translate  # and translates them on your computer if they are not in your language
hushcaps --lyrics             # with music, shows the lyrics of the song (goes online)
hushcaps --only-lyrics        # only the lyrics, without listening: starts at once
```

`hushcaps --help` tells the rest.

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
| Only with `--lyrics` | lrc.red and LRCLIB, to ask for the lyrics | Title and artist of the song. Never the sound | Do not use the option: it is off by default |

As with any connection, those sites see your IP address.

**There is no telemetry either**, neither ours nor from the libraries, and it is a rule of the project: if any diagnostic data were ever needed, it would stay on your computer. Details, and how it is checked, in [PRIVACY.md](PRIVACY.md#privacy).

## YouTube captions

With `--youtube`, videos that already have captions show those at their time, with no transcription delay and even with the player muted. If there are none, or something else is playing, it transcribes as usual.

- Linux only. It needs [`playerctl`](https://github.com/altdesktop/playerctl) and a browser that tells the address of the video; tested with Firefox.
- It is the `youtube` part of the [installation](#install), which adds [yt-dlp](https://github.com/yt-dlp/yt-dlp). YouTube changes often: if it stops working, try `uv tool upgrade hushcaps`.
- They come in the language of your system (`LANG`): written by somebody, automatic or, failing that, translated by YouTube, which often refuses to. If none of that is available, in the language of the video. `--lang` has no say.
- If you pause the video, the line stops at its word and hides. When you play it again, it comes back and goes on from there.
- If the video stalls while loading, the captions may run ahead until it goes on.

### Translating them on your computer

With `--translate`, if there are no captions in your language they are translated right here, and the text is sent to nobody. For now, between English and Spanish.

- It goes together with `--youtube`, and is the `translate` part of the [installation](#install). The model is 80 MB, downloaded once for each direction.
- It starts where the video is: the first sentences come out in half a second. A 14-minute talk took 11 s with two threads and up to 175 MB of memory (Ryzen 7 5800X).
- It is rather literal and sometimes mixes up words with several meanings. The time of each translated word is approximate.
- It only translates YouTube captions, not what is transcribed from the sound.

### Lyrics

With `--lyrics`, a song shows its lyrics instead of what the model understands, which with music is little.

- The player has to say the title and the artist: Spotify, YouTube Music, most music players, and YouTube videos titled like "Artist - Song". It uses `playerctl`. Anything else is transcribed as usual, and nobody is asked about it.
- They come from [lrc.red](https://lrc.red), which often knows when each word is sung, or else from [LRCLIB](https://lrclib.net), which knows when each line is: there the time of the words is a guess.
- When a video is longer than the record, they are placed with the video's captions if `--youtube` is on too. Without a way to place them, they are not shown.
- With `--json`, `move 0.25` brings them a quarter of a second earlier and `move -0.25` later. It is remembered for each song.
- `qml/Stage.qml` draws the whole song for a full screen karaoke, with eight looks: its `look` property.

## The window

`hushcaps --window` puts the subtitles over everything, without getting in the way of clicks, and an icon next to the clock to turn them on, change the style or open the settings. `--settings` opens the settings straight away.

| Style | How it looks |
|---|---|
| **Lyrics** | Like the lyrics of a song: the line being said, the one before and the next |
| **Cinema** | Only the text, with a shadow. Words come in as they are said |
| **Island** | A small pill that fits each line |
| **AI** | A pill with coloured light, which folds into a star in the silences |

The AI style has four lights to choose from:

![The lights of the AI style: Following, Dawn, On arrival and Outline](docs/lights.gif)

Each word lights up at its exact time with YouTube captions. When transcribing, the light runs through each line as it comes out, as there the voice has already gone by.

<img src="docs/settings.png" width="420" alt="The settings: a moving sample, the style, the language, YouTube captions and transcripts">

- It is the `window` part of the [installation](#install). Without it, `--window` opens a much simpler window.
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
| `lyrics` | `true`, `false` | `false` |
| `translate` | `true`, `false` | `false` |
| `captions_lang` | `es`, `pt-BR`…, or empty for the system's | empty |
| `look` | `lyrics`, `cinema`, `island`, `ai` | `lyrics` |
| `glow`, the light of `ai` | `follow`, `dawn`, `arrive`, `outline` | `follow` |
| `stage`, the look of the full screen lyrics | `list`, `cover`, `single`, `word`, `classic`, `neon`, `wave`, `paper` | `list` |
| `size` | 0.6 to 1.6 | `1` |
| `position` | `bottom`, `top` | `bottom` |
| `margin` | pixels to the edge | `56` |

The last five are for `--window` and for other interfaces that use the same drawings (below).

## From another program

`hushcaps --json` writes one object per line and takes orders on standard input:

```
{"state": "downloading", "percent": 40}
{"state": "listening"}
{"state": "paused"}
{"line": "Ever since, seeking revenge,"}
{"source": "youtube"}
{"error": "..."}
```

With YouTube captions, `state` also tells whether the video is `playing`, `paused` or `stopped`, and every line brings its words, with the seconds left for each, and the next line:

```
{"line": "Hello everybody", "words": [[0.3, "Hello"], [0.6, "everybody"]], "next": "Today we are going to"}
```

With `--lyrics` there are two more: the whole song when it starts (`null` when it ends), and the second it is at whenever that changes. `Stage.qml` takes them with `song()` and `place()`:

```
{"song": {"title": "Storm", "artist": "The Keepers", "lines": [{"words": [[10.0, "The"], [10.5, "storm"]], "until": 11.4, "side": 0, "back": "(oh)", "whole": false}]}}
{"at": 9.75, "running": true}
```

| Order | Answer |
|---|---|
| `save PATH` | `{"saved": "PATH"}`, or `null` if nothing has been said yet |
| `move SECONDS` | `{"moved": 0.25}`, how much earlier the lyrics of this song are now, or `null` if there are none |
| `quit` | ends |

The animated styles are plain Qt Quick, tied to no desktop. `hushcaps --qml` tells where they are: load `Captions.qml` and hand it every line with `line()` and those three states with `pace()`.

## Limits

- It gets names, acronyms and overlapping voices wrong. Do not make it your only source for anything important.
- It does not tell speakers apart.
- It only translates YouTube captions, and only between English and Spanish. What it transcribes stays in the language of the voice.
- When the language changes without a pause, it may miss a few words.

## Development

```sh
git clone https://github.com/evaristo-117/hushcaps && cd hushcaps
uv venv && uv pip install -e '.[dev,window,youtube,translate]'
.venv/bin/pytest
.venv/bin/ruff check . && .venv/bin/ruff format --check .
```

| File | What it does |
|---|---|
| `lines.py` | Where each line is cut |
| `engine.py` | From sound to lines |
| `audio.py` | Where the sound comes from on each system |
| `privacy.py` | Turns off the telemetry of the engine |
| `models.py` | Downloads and checks the models |
| `youtube.py` | The captions of YouTube, with `--youtube` |
| `lyrics.py` | The lyrics of the songs, with `--lyrics` |
| `translate.py` | The translation, with `--translate` |
| `config.py` | The settings |
| `qml/` | The animated styles and the windows |
| `cli.py` | The terminal and the JSON |
| `app.py`, `texts.py` | The window, the settings, the icon and their words |
| `window.py` | The simple window, without PySide6 |
| `docs/demo.py` | Draws the pictures of this page |

No change that sends usage data is accepted: see [PRIVACY.md](PRIVACY.md#for-contributors).

## Licences

The code is [MIT](LICENSE). The models are not included: they are the community models of [Kroko ASR](https://huggingface.co/Banafo/Kroko-ASR), under CC-BY-SA, as published by [sherpa-onnx](https://github.com/k2-fsa/sherpa-onnx) (Apache 2.0), which is also the engine. Those of translation are [OPUS-MT](https://github.com/Helsinki-NLP/Opus-MT), of the University of Helsinki (Apache 2.0), [converted](https://huggingface.co/manancode/opus-mt-en-es-ctranslate2-android) for [CTranslate2](https://github.com/OpenNMT/CTranslate2) (MIT). The recording in `tests/` is from [LibriVox](https://archive.org/details/fabulas_esopo_01_librivox), in the public domain.
