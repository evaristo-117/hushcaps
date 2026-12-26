# Privacy

*[Español abajo](#privacidad)*

**Rule of the project: `hushcaps` collects no telemetry. If any usage or diagnostic data were ever needed, it would stay on the computer it runs on and never be sent.**

| Data | Collected? | Leaves the computer? |
|---|---|---|
| Usage, statistics, identifiers | No | No |
| Error reports | No: they are only shown on screen | No |
| Sound | Processed in memory and dropped | No |
| Text | In memory; in a file only if you ask (`--save` or the `save` order) | No |
| Text translated with `--translate` | In memory | No: it is translated on your computer |
| YouTube video you watch | Only with `--youtube`, to ask for its captions | Yes, to YouTube |
| Title and artist of the song | Only with `--lyrics`, to ask for its lyrics | Yes, to lrc.red and LRCLIB |

The speech model is downloaded from GitHub the first time, and the translation one from Hugging Face if you use `--translate`. None of those downloads, `--youtube` or `--lyrics` are telemetry, but those sites see your IP address, as with any connection.

## The telemetry of the libraries

ONNX Runtime, the engine inside sherpa-onnx, includes Microsoft telemetry in some versions:

| System | In the version we use (sherpa-onnx 2.0.4) | What we do |
|---|---|---|
| Linux and macOS | It lacks the part that sends | Turned off all the same |
| Windows | On by default: it gives events to Windows, which may send them depending on your diagnostics settings | Turned off before the engine starts. If that fails, `hushcaps` does not start |

Newer versions can send it over the internet on every system. That is why the version is pinned in `pyproject.toml`.

## For contributors

- No change that sends usage data is accepted, not even anonymous or optional.
- Only `models.py`, `youtube.py` and `lyrics.py` may use the network. `tests/test_privacy.py` checks it.
- Before changing the version of sherpa-onnx, read the [privacy note of ONNX Runtime](https://github.com/microsoft/onnxruntime/blob/main/docs/Privacy.md) and run the tests on the three systems.

---

# Privacidad

*[English above](#privacy)*

**Regla del proyecto: `hushcaps` no recopila telemetría. Si algún día hiciera falta algún dato de uso o de diagnóstico, se quedaría en el equipo donde se ejecuta y nunca se enviaría.**

| Dato | ¿Se recopila? | ¿Sale del equipo? |
|---|---|---|
| Uso, estadísticas, identificadores | No | No |
| Informes de errores | No: solo se ven en pantalla | No |
| Sonido | Se procesa en memoria y se descarta | No |
| Texto | En memoria; en un archivo solo si lo pides (`--save` o la orden `save`) | No |
| Texto que se traduce con `--translate` | En memoria | No: se traduce en tu equipo |
| Vídeo de YouTube que ves | Solo con `--youtube`, para pedir sus subtítulos | Sí, a YouTube |
| Título y artista de la canción | Solo con `--lyrics`, para pedir su letra | Sí, a lrc.red y LRCLIB |

El modelo de voz se descarga de GitHub la primera vez, y el de traducción, de Hugging Face si usas `--translate`. Ni esas descargas ni `--youtube` ni `--lyrics` son telemetría, pero esos sitios ven tu dirección IP, como en cualquier conexión.

## La telemetría de las librerías

ONNX Runtime, el motor que va dentro de sherpa-onnx, incluye telemetría de Microsoft en algunas versiones:

| Sistema | En la versión que usamos (sherpa-onnx 2.0.4) | Qué hacemos |
|---|---|---|
| Linux y macOS | No lleva el módulo de envío | Se apaga igualmente |
| Windows | Encendida de serie: da eventos a Windows, que puede enviarlos según tu configuración de diagnóstico | Se apaga antes de arrancar el motor. Si no se puede, `hushcaps` no arranca |

Las versiones más nuevas pueden enviarla por internet en todos los sistemas. Por eso la versión está fijada en `pyproject.toml`.

## Para quien contribuya

- No se acepta ningún cambio que envíe datos de uso, ni siquiera anónimos u opcionales.
- Solo `models.py`, `youtube.py` y `lyrics.py` pueden usar la red. `tests/test_privacy.py` lo comprueba.
- Antes de cambiar la versión de sherpa-onnx, revisa la [nota de privacidad de ONNX Runtime](https://github.com/microsoft/onnxruntime/blob/main/docs/Privacy.md) y ejecuta las pruebas en los tres sistemas.
