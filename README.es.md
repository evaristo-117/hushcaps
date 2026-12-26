# hushcaps

Subtítulos en vivo de **lo que suena en tu equipo**: un vídeo, una llamada, un directo. Para leer cuando no puedes escuchar.

*[English](README.md)*

![Los cuatro estilos, iluminando cada palabra: Letra, Cine, Isla e IA](docs/styles.gif)

- **Privado.** Todo ocurre en tu equipo. El sonido no se envía ni se guarda. [Por qué no se conecta a internet](#por-qué-no-se-conecta-a-internet).
- **Ligero.** Usa cerca del 4 % de un núcleo (medido en un Ryzen 7 5800X) y unos 300 MB de memoria. No necesita tarjeta gráfica.
- **Se deja leer.** Salen líneas cortas que ya no cambian, entre uno y dos segundos después de la voz.

## Qué sabe hacer

| | Qué | Dónde |
|---|---|---|
| **Escuchar** | Lo que suene en el equipo, el micrófono, un archivo WAV o el sonido de otro programa | Linux, Windows; macOS con un dispositivo virtual |
| **Entender** | Español, inglés, francés y alemán. El modelo español también se defiende en inglés, para vídeos que mezclan los dos | Todos |
| **Mostrar** | En la terminal, o encima de todo con [cuatro estilos animados](#la-ventana) | Todos |
| **Usar los subtítulos de YouTube** | Si el vídeo los tiene: sin retraso, cada palabra a su tiempo y aunque esté en silencio | Linux, opcional |
| **Traducir** | Esos subtítulos, entre inglés y español, [en tu equipo](#traducirlos-en-tu-equipo) | Linux, opcional |
| **Guardar** | La transcripción, sobre la marcha (`--save`) o cuando lo pidas | Todos |
| **Ajustarse** | Largo de las líneas, estilo, luz, tamaño y posición, en una ventana o en un archivo | Todos |
| **Trabajar con otros** | [Líneas de JSON](#usarlo-desde-otro-programa) y los dibujos en Qt Quick, para tu escritorio o tu programa | Todos |

Windows y macOS pasan las pruebas automáticas, pero [nadie los ha probado aún en un equipo real](#dónde-funciona). Lo que no hace está en [Limitaciones](#limitaciones).

## Instalar

Hace falta Python 3.10 o más nuevo y [uv](https://docs.astral.sh/uv/). Con la ventana y sus estilos:

```sh
uv tool install 'hushcaps[window] @ git+https://github.com/evaristo-117/hushcaps'
```

En Linux, con todo:

```sh
uv tool install 'hushcaps[window,youtube,translate] @ git+https://github.com/evaristo-117/hushcaps'
```

| Parte | Qué añade | Ocupa |
|---|---|---|
| *(ninguna)* | La terminal, el JSON y una ventana sencilla | |
| `window` | Los estilos, los ajustes y el icono de la bandeja | 80 MB de descarga, 250 en disco |
| `youtube` | Los subtítulos de YouTube | Unos pocos MB |
| `translate` | La traducción de esos subtítulos | La librería, y 80 MB por cada sentido |

La primera vez descarga el modelo de voz (118 MB el español, 55 MB los demás). Después funciona sin conexión.

## Usar

```sh
hushcaps                      # en la terminal
hushcaps --window             # encima de todo, con icono en la bandeja
hushcaps --settings           # la ventana de ajustes
hushcaps --lang en            # es, en, fr o de
hushcaps --save charla.txt    # además lo guarda en un archivo
hushcaps --letters 30         # líneas más cortas, que salen antes
hushcaps --file audio.wav     # transcribe un WAV
hushcaps --mic                # escucha el micrófono
hushcaps --youtube            # usa los subtítulos de YouTube si los hay (se conecta)
hushcaps --youtube --translate  # y los traduce en tu equipo si no están en tu idioma
hushcaps --lyrics             # con música, muestra la letra de la canción (se conecta)
hushcaps --only-lyrics        # solo las letras, sin escuchar: arranca al momento
```

El modelo español también se defiende con el inglés, así que sirve para vídeos que mezclan los dos.

## Por qué no se conecta a internet

Para transcribir no le hace falta: el modelo de voz está en tu disco y trabaja en tu procesador.

| Motivo | Qué significa para ti |
|---|---|
| Privacidad | Lo que suena en tu equipo puede ser una llamada, una reunión o una clase. No sale de él. |
| Sin cuentas ni pagos | No hay que registrarse, ni pagar por minuto, ni poner una clave. |
| Funciona siempre | En un avión, con mala conexión o si un servicio cierra. |
| Retraso estable | No depende de tu conexión ni de un servidor ocupado. |
| Se puede comprobar | El código es abierto. Desconecta la red y verás que sigue igual. |

Solo hay tres excepciones:

| Cuándo se conecta | A dónde | Qué envía | Cómo evitarlo |
|---|---|---|---|
| La primera vez con cada idioma | GitHub, a descargar el modelo | Nada tuyo: es una descarga normal | Copia la carpeta del modelo desde otro equipo |
| La primera vez que usas `--translate` | Hugging Face, a descargar el traductor | Nada tuyo: es una descarga normal | No uses la opción: está apagada de serie |
| Solo si pones `--youtube` | YouTube, a pedir los subtítulos | Qué vídeo estás viendo y tu idioma. Nunca el sonido | No uses la opción: está apagada de serie |
| Solo si pones `--lyrics` | lrc.red y LRCLIB, a pedir la letra | Título y artista de la canción. Nunca el sonido | No uses la opción: está apagada de serie |

Como en cualquier conexión, esos sitios ven tu dirección IP.

**Tampoco hay telemetría**, ni nuestra ni de las librerías, y es una regla del proyecto: si algún día hiciera falta algún dato de diagnóstico, se quedaría en tu equipo. Los detalles y cómo se comprueba, en [PRIVACY.md](PRIVACY.md#privacidad).

## Los subtítulos de YouTube

Muchos vídeos de YouTube ya traen subtítulos. Con `--youtube` se muestran esos a su tiempo, sin el retraso de transcribir y aunque el reproductor esté en silencio. Si el vídeo no tiene, o suena otra cosa, transcribe como siempre.

- Solo en Linux. Necesita [`playerctl`](https://github.com/altdesktop/playerctl) y un navegador que informe de la dirección del vídeo; probado con Firefox.
- Es la parte `youtube` de la [instalación](#instalar), que añade [yt-dlp](https://github.com/yt-dlp/yt-dlp). YouTube cambia a menudo: si deja de funcionar, prueba `uv tool upgrade hushcaps`.
- Salen en el idioma de tu sistema (`LANG`): los escritos por alguien, los automáticos o, si no hay, traducidos por YouTube, que a menudo rechaza esas traducciones. Si nada de eso está disponible, en el idioma del vídeo. `--lang` no influye.
- Si pausas el vídeo, la frase se detiene en su palabra y se esconde. Al reanudarlo, vuelve y sigue desde ahí.
- Si el vídeo se queda cargando, los subtítulos pueden adelantarse hasta que siga.

### Traducirlos en tu equipo

Con `--translate`, si no hay subtítulos en tu idioma se traducen aquí mismo, sin enviar el texto a nadie. De momento, entre inglés y español.

- Va junto con `--youtube`, y es la parte `translate` de la [instalación](#instalar). El modelo son 80 MB, que se descargan una vez por sentido.
- Empieza por donde va el vídeo: las primeras frases salen en medio segundo. Una charla de 14 minutos costó 11 s con dos hilos y hasta 175 MB de memoria (Ryzen 7 5800X).
- Es algo literal y a veces confunde palabras con varios sentidos. El tiempo de cada palabra traducida es aproximado.
- Solo traduce los subtítulos de YouTube, no lo que se transcribe del sonido.

### Letras de canciones

Con `--lyrics`, una canción muestra su letra en vez de lo que entiende el modelo, que con música es poco.

- El reproductor tiene que decir el título y el artista: Spotify, YouTube Music, casi todos los de música y los vídeos de YouTube titulados como «Artista - Canción». Usa `playerctl`. Lo demás se transcribe como siempre, sin preguntar a nadie.
- Vienen de [lrc.red](https://lrc.red), que a menudo sabe cuándo se canta cada palabra, o si no de [LRCLIB](https://lrclib.net), que sabe cuándo empieza cada línea: ahí el tiempo de las palabras es aproximado.
- Si un vídeo dura más que el disco, se colocan con los subtítulos del vídeo cuando `--youtube` también está puesto. Si no hay forma de colocarlas, no se muestran.
- Con `--json`, `move 0.25` las adelanta un cuarto de segundo y `move -0.25` las atrasa. Se recuerda para cada canción.
- `qml/Stage.qml` dibuja la canción entera, para un karaoke a pantalla completa, con ocho estilos: su propiedad `look`.

## La ventana

`hushcaps --window` pone los subtítulos encima de todo, sin estorbar a los clics, y un icono junto al reloj para encenderlos, cambiar de estilo o abrir los ajustes. Con `--settings` se abren los ajustes directamente.

| Estilo | Cómo es |
|---|---|
| **Letra** | Como la letra de una canción: la línea que se dice, la anterior y la siguiente |
| **Cine** | Solo el texto, con sombra. Las palabras entran al decirse |
| **Isla** | Una cápsula pequeña que se ajusta a cada línea |
| **IA** | Una cápsula con luz de colores, que se pliega en una estrella al callar |

El estilo IA tiene cuatro luces para elegir:

![Las luces del estilo IA: Luz que sigue, Amanecer, Al llegar y Contorno](docs/lights.gif)

Con los subtítulos de YouTube, cada palabra se ilumina en su momento exacto. Al transcribir, la luz recorre cada línea cuando sale, porque ahí la voz ya ha pasado.

<img src="docs/settings.png" width="420" alt="Los ajustes: una muestra en movimiento, el estilo, el idioma, los subtítulos de YouTube y las transcripciones">

- Es la parte `window` de la [instalación](#instalar). Sin ella, `--window` abre una ventana mucho más sencilla.
- **Linux:** `hushcaps --add-to-menu` lo añade al menú de aplicaciones. Hace falta en GNOME, que no muestra iconos junto al reloj sin una extensión. En Wayland usa el modo X11, porque Wayland no deja que una ventana elija su sitio ni se quede encima.
- En Debian y Ubuntu puede faltar un paquete: `sudo apt install libxcb-cursor0`.

## Dónde funciona

| Sistema | Lo que suena en el equipo | Hace falta | Estado |
|---|---|---|---|
| Linux (PipeWire o PulseAudio) | Sí | `parec` o `pw-record` | Probado |
| Windows 10 y 11 | Sí | Nada más | **Sin probar en un equipo real** |
| macOS | Con un dispositivo virtual | [BlackHole](https://github.com/ExistentialAudio/BlackHole) | **Sin probar en un equipo real** |

**macOS** no deja grabar su propia salida. Instala BlackHole (`brew install blackhole-2ch`), crea en *Configuración de Audio MIDI* un dispositivo de salida múltiple con tus altavoces y BlackHole, y elígelo como salida. `hushcaps` encuentra BlackHole solo.

**Con cualquier otro sistema o fuente** puedes pasarle el sonido tú:

```sh
ffmpeg -i video.mp4 -f s16le -ac 1 -ar 16000 - | hushcaps --stdin
```

La ventana sencilla usa tkinter, que en algunos Linux va aparte (`python3-tk`, `tk`).

## Ajustes

Se guardan en un solo archivo, que comparten el programa y cualquier interfaz que lo use. Lo que escribas al arrancar (`--lang en`) manda sobre el archivo.

| Sistema | Archivo |
|---|---|
| Linux | `~/.config/hushcaps/config.json` |
| Windows | `%APPDATA%\hushcaps\config.json` |
| macOS | `~/Library/Application Support/hushcaps/config.json` |

| Ajuste | Valores | De serie |
|---|---|---|
| `lang` | `es`, `en`, `fr`, `de` | `es` |
| `letters` | de 20 a 100 | `44` |
| `youtube` | `true`, `false` | `false` |
| `lyrics` | `true`, `false` | `false` |
| `translate` | `true`, `false` | `false` |
| `captions_lang` | `es`, `pt-BR`…, o vacío para el del sistema | vacío |
| `look` | `lyrics`, `cinema`, `island`, `ai` | `lyrics` |
| `glow`, la luz de `ai` | `follow`, `dawn`, `arrive`, `outline` | `follow` |
| `stage`, el estilo de la letra a pantalla completa | `list`, `cover`, `single`, `word`, `classic`, `neon`, `wave`, `paper` | `list` |
| `size` | de 0.6 a 1.6 | `1` |
| `position` | `bottom`, `top` | `bottom` |
| `margin` | píxeles hasta el borde | `56` |

Los cinco últimos son para `--window` y para otras interfaces que usen los mismos dibujos (abajo).

## Usarlo desde otro programa

`hushcaps --json` escribe un objeto por línea y acepta órdenes por la entrada estándar:

```
{"state": "downloading", "percent": 40}
{"state": "listening"}
{"state": "paused"}
{"line": "Desde entonces, buscando vengarse,"}
{"source": "youtube"}
{"error": "..."}
```

Con los subtítulos de YouTube, `state` dice también si el vídeo está en marcha (`playing`), en pausa (`paused`) o ya no está (`stopped`), y cada línea trae sus palabras, con los segundos que faltan para cada una, y la línea siguiente:

```
{"line": "Hola a todos", "words": [[0.3, "Hola"], [0.6, "a"], [0.8, "todos"]], "next": "Hoy vamos a"}
```

Los estilos animados están hechos en Qt Quick, sin depender de ningún escritorio. `hushcaps --qml` dice dónde están: carga `Captions.qml` y pásale cada línea con `line()` y esos tres estados con `pace()`.

Con `--lyrics` hay dos más: la canción entera cuando empieza (`null` cuando acaba) y el segundo por el que va cada vez que cambia. `Stage.qml` los recibe con `song()` y `place()`:

```
{"song": {"title": "Storm", "artist": "The Keepers", "lines": [{"words": [[10.0, "The"], [10.5, "storm"]], "until": 11.4, "side": 0, "back": "(oh)", "whole": false}]}}
{"at": 9.75, "running": true}
```

| Orden | Respuesta |
|---|---|
| `save RUTA` | `{"saved": "RUTA"}`, o `null` si aún no se ha dicho nada |
| `move SEGUNDOS` | `{"moved": 0.25}`, cuánto se adelanta ahora la letra de esta canción, o `null` si no hay |
| `quit` | termina |

## Limitaciones

- Se equivoca con nombres propios, siglas y voces encimadas. No lo uses como única fuente para algo importante.
- No distingue quién habla.
- Solo traduce los subtítulos de YouTube, y solo entre inglés y español. Lo que transcribe se queda en el idioma de la voz.
- Si se cambia de idioma sin pausa, puede perder unas palabras.

## Desarrollo

```sh
git clone https://github.com/evaristo-117/hushcaps && cd hushcaps
uv venv && uv pip install -e '.[dev,window,youtube,translate]'
.venv/bin/pytest
.venv/bin/ruff check . && .venv/bin/ruff format --check .
```

| Archivo | Qué hace |
|---|---|
| `lines.py` | Dónde se corta cada línea |
| `engine.py` | De sonido a líneas |
| `audio.py` | De dónde sale el sonido en cada sistema |
| `privacy.py` | Apaga la telemetría del motor |
| `models.py` | Descarga y comprueba los modelos |
| `translate.py` | La traducción, con `--translate` |
| `config.py` | Los ajustes |
| `qml/` | Los estilos animados |
| `youtube.py` | Los subtítulos de YouTube, con `--youtube` |
| `lyrics.py` | Las letras de las canciones, con `--lyrics` |
| `cli.py` | La terminal y el JSON |
| `app.py`, `texts.py` | La ventana, los ajustes, el icono y sus textos |
| `window.py` | La ventana sencilla, sin PySide6 |
| `docs/demo.py` | Dibuja las imágenes de esta página |

## Licencias

El código es [MIT](LICENSE). Los modelos no van incluidos: son los comunitarios de [Kroko ASR](https://huggingface.co/Banafo/Kroko-ASR), con licencia CC-BY-SA, en la versión que publica [sherpa-onnx](https://github.com/k2-fsa/sherpa-onnx) (Apache 2.0), que es también el motor. Los de traducción son [OPUS-MT](https://github.com/Helsinki-NLP/Opus-MT), de la Universidad de Helsinki (Apache 2.0), [convertidos](https://huggingface.co/manancode/opus-mt-en-es-ctranslate2-android) para [CTranslate2](https://github.com/OpenNMT/CTranslate2) (MIT). La grabación de `tests/` es de [LibriVox](https://archive.org/details/fabulas_esopo_01_librivox), de dominio público.
