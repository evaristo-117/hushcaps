"""No telemetry, of any kind: not ours, and not that of the libraries.

ONNX Runtime, the engine inside sherpa-onnx, has some of Microsoft's. In the
version used here it is only in the Windows library, on by default. It is turned
off here before the engine starts, so not even its first event comes out. If it
cannot be turned off, subtitula does not start.

Newer versions can send it over the internet on every system: that is why
pyproject.toml asks for one exact version. Before changing it, see PRIVACY.md.
"""

import ctypes
import importlib.util
import os
from pathlib import Path

LIBRARIES = ("onnxruntime.dll", "libonnxruntime.dylib", "libonnxruntime.so")
API = 11  # any version from when the switch exists; the table only grows at the end
DISABLE = 6  # OrtApi::DisableTelemetryEvents, its place in that table


def engine_folder():
    return Path(importlib.util.find_spec("sherpa_onnx").origin).parent / "lib"


def no_telemetry():
    """To be called before importing sherpa_onnx."""
    os.environ["ORT_DISABLE_TELEMETRY"] = "1"  # what newer versions look at
    try:
        path = next(p for n in LIBRARIES if (p := engine_folder() / n).is_file())
        library = ctypes.CDLL(str(path))
        library.OrtGetApiBase.restype = ctypes.POINTER(ctypes.c_void_p)
        # On 64 bits there is one way to call; 32-bit Windows has its own for this
        kind = getattr(ctypes, "WINFUNCTYPE", ctypes.CFUNCTYPE)
        get_api = kind(ctypes.POINTER(ctypes.c_void_p), ctypes.c_uint32)
        table = get_api(library.OrtGetApiBase()[0])(API)
        # The switch is for the whole process: it does not look at its argument
        status = kind(ctypes.c_void_p, ctypes.c_void_p)(table[DISABLE])(None)
    except Exception as e:
        raise RuntimeError(f"the telemetry of the engine cannot be turned off: {e}") from e
    if status:
        raise RuntimeError("the telemetry of the engine cannot be turned off")
