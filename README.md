# subtitula

Subtítulos en vivo de **lo que esté sonando en tu computadora**: un vídeo, una llamada, un directo. Para leer cuando no puedes escuchar.

*[English](README.en.md)*

- **Privado.** Todo ocurre en tu equipo. El sonido no se envía ni se guarda.
- **Ligero.** Usa cerca del 4 % de un núcleo (medido en un Ryzen 7 5800X) y unos 300 MB de memoria. No necesita tarjeta gráfica.
- **Se deja leer.** Salen líneas cortas que ya no cambian, entre uno y dos segundos después de la voz.

## Instalar

Hace falta Python 3.10 o más nuevo. Con [uv](https://docs.astral.sh/uv/) o con [pipx](https://pipx.pypa.io/), desde la carpeta del proyecto:

```sh
uv tool install .     # o bien: pipx install .
```

La primera vez descarga el modelo de voz (118 MB el español, 55 MB los demás). Después funciona sin conexión.

## Usar

```sh
subtitula                      # en la terminal
subtitula --window             # en una ventana flotante
subtitula --lang en            # es, en, fr o de
subtitula --save charla.txt    # además lo guarda en un archivo
subtitula --letters 30         # líneas más cortas, que salen antes
subtitula --file audio.wav     # transcribe un WAV
subtitula --mic                # escucha el micrófono
```

El modelo español también se defiende con el inglés, así que sirve para vídeos que mezclan los dos.

## Dónde funciona

| Sistema | Lo que suena en el equipo | Hace falta | Estado |
|---|---|---|---|
| Linux (PipeWire o PulseAudio) | Sí | `parec` o `pw-record` | Probado |
| Windows 10 y 11 | Sí | Nada más | **Sin probar en un equipo real** |
| macOS | Con un dispositivo virtual | [BlackHole](https://github.com/ExistentialAudio/BlackHole) | **Sin probar en un equipo real** |

**macOS** no deja grabar su propia salida. Instala BlackHole (`brew install blackhole-2ch`), crea en *Configuración de Audio MIDI* un dispositivo de salida múltiple con tus altavoces y BlackHole, y elígelo como salida. `subtitula` encuentra BlackHole solo.

**Con cualquier otro sistema o fuente** puedes pasarle el sonido tú:

```sh
ffmpeg -i video.mp4 -f s16le -ac 1 -ar 16000 - | subtitula --stdin
```

La ventana usa tkinter, que en algunos Linux va aparte (`python3-tk`, `tk`). En Wayland, que se quede por encima de las demás depende del escritorio.

## Usarlo desde otro programa

`subtitula --json` escribe un objeto por línea y acepta órdenes por la entrada estándar:

```
{"state": "downloading", "percent": 40}
{"state": "listening"}
{"line": "Desde entonces, buscando vengarse,"}
{"error": "..."}
```

| Orden | Respuesta |
|---|---|
| `save RUTA` | `{"saved": "RUTA"}`, o `null` si aún no se ha dicho nada |
| `quit` | termina |

## Limitaciones

- Se equivoca con nombres propios, siglas y voces encimadas. No lo uses como única fuente para algo importante.
- No distingue quién habla ni traduce.
- Si se cambia de idioma sin pausa, puede perder unas palabras.

## Desarrollo

```sh
uv venv && uv pip install -e '.[dev]'
.venv/bin/pytest
.venv/bin/ruff check . && .venv/bin/ruff format --check .
```

| Archivo | Qué hace |
|---|---|
| `lines.py` | Dónde se corta cada línea |
| `engine.py` | De sonido a líneas |
| `audio.py` | De dónde sale el sonido en cada sistema |
| `models.py` | Descarga y comprueba los modelos |
| `cli.py`, `window.py` | La terminal, el JSON y la ventana |

## Licencias

El código es [MIT](LICENSE). Los modelos no van incluidos: son los comunitarios de [Kroko ASR](https://huggingface.co/Banafo/Kroko-ASR), con licencia CC-BY-SA, en la versión que publica [sherpa-onnx](https://github.com/k2-fsa/sherpa-onnx) (Apache 2.0), que es también el motor. La grabación de `tests/` es de [LibriVox](https://archive.org/details/fabulas_esopo_01_librivox), de dominio público.
