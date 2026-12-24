"""Downloads the speech models once and checks them.

They are the community models of Kroko ASR (https://kroko.ai, CC-BY-SA), in the
form published by the sherpa-onnx project. They are not part of this repository.
"""

import hashlib
import os
import shutil
import sys
import tarfile
import tempfile
import urllib.request
from pathlib import Path

BASE = "https://github.com/k2-fsa/sherpa-onnx/releases/download/asr-models/"
NAME = "sherpa-onnx-streaming-zipformer-{}-kroko-2025-08-06.tar.bz2"
SHA256 = {
    "es": "31b2230a95d23290b308b393da930015a4b2105cb3abb9367aed35f7fcf29cf1",
    "en": "c8676e5ff9ac2a85296e53ee0fd4d5fb1db6770e7a7647166eeafe349ade6834",
    "fr": "e6ffd3dc43725cd6c8137b05c739f15607d0df946b9b90eb141e10059efca024",
    "de": "9e27b783c20e67b0d0f13a258c1861fce199917c969d9176a438bee38df64962",
}
FILES = ("tokens.txt", "encoder.onnx", "decoder.onnx", "joiner.onnx")


def home():
    """Where the models live. SUBTITULA_HOME overrides it."""
    if os.environ.get("SUBTITULA_HOME"):
        return Path(os.environ["SUBTITULA_HOME"])
    if sys.platform == "win32":
        base = os.environ.get("LOCALAPPDATA") or Path.home() / "AppData/Local"
    elif sys.platform == "darwin":
        base = Path.home() / "Library/Application Support"
    else:
        base = os.environ.get("XDG_DATA_HOME") or Path.home() / ".local/share"
    return Path(base) / "subtitula"


def get(lang, progress=lambda done, total: None):
    """The folder of the model for `lang`, downloading it the first time."""
    folder = home() / "models" / lang
    if all((folder / f).is_file() for f in FILES):
        return folder
    folder.parent.mkdir(parents=True, exist_ok=True)
    # Built next to its place and moved at the end: a download cut half way
    # never looks like a good one.
    with tempfile.TemporaryDirectory(dir=folder.parent) as tmp:
        packed = Path(tmp) / "model.tar.bz2"
        check = hashlib.sha256()
        url = BASE + NAME.format(lang)
        with urllib.request.urlopen(url, timeout=60) as src, open(packed, "wb") as out:
            total, done = int(src.headers.get("Content-Length") or 0), 0
            while chunk := src.read(1 << 18):
                out.write(chunk)
                check.update(chunk)
                done += len(chunk)
                progress(done, total)
        if check.hexdigest() != SHA256[lang]:
            raise RuntimeError("the downloaded model is damaged, try again")
        new = Path(tmp) / "model"
        new.mkdir()
        with tarfile.open(packed) as tar:
            for member in tar:
                # Only the files we know, by name: nothing else gets written
                name = member.name.rsplit("/", 1)[-1]
                if member.isfile() and name in FILES:
                    with tar.extractfile(member) as src, open(new / name, "wb") as out:
                        shutil.copyfileobj(src, out)
        missing = [f for f in FILES if not (new / f).is_file()]
        if missing:
            raise RuntimeError("the model lacks " + ", ".join(missing))
        shutil.rmtree(folder, ignore_errors=True)
        new.rename(folder)
    return folder
