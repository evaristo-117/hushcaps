"""Downloads the speech models once and checks them.

Those of speech are the community models of Kroko ASR (https://kroko.ai, CC-BY-SA), in the
form published by the sherpa-onnx project. Those of translation, further
down, are OPUS-MT. None is part of this repository.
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
# OPUS-MT of the University of Helsinki, converted to CTranslate2. The exact
# version, so that what is checked is always what is downloaded.
TRANSLATION = "https://huggingface.co/manancode/opus-mt-{}-ctranslate2-android/resolve/{}/{}"
_CONFIG = "8f6496adfc930cbfecbe8281112197705c488fab47d34b4829b06d7f478909af"
_WORDS = "040e48c9d00734f48506e052695837720bd1f6aa01c70636cde83038362baf19"
_EN = "4dd547c24816a335e7b0b2e63376a8f1b3cbfc671eda5ab808dd44fdadaa8791"
_ES = "e236ee6d866b635c0142114f8647f39831f9d92534aa2aad75c942f6a78ad0e3"
TRANSLATIONS = {
    ("en", "es"): (
        "48e9476d8298d0b29f2f1d315a3e650399ae5abc",
        {
            "model.bin": "30c5c2de08329c61860777fbe471e2dd413f64adbde543b2848b5ac3b5d6f865",
            "config.json": _CONFIG,
            "shared_vocabulary.json": _WORDS,
            "source.spm": _EN,
            "target.spm": _ES,
        },
    ),
    ("es", "en"): (
        "3fbfc5fd9e7a1c3fbf35589ece9ecaf5476737f7",
        {
            "model.bin": "44c5adc2c680f27c14c991e5ab7f74f38b41597153f7123bc8f6455f09a3b38b",
            "config.json": _CONFIG,
            "shared_vocabulary.json": _WORDS,
            "source.spm": _ES,
            "target.spm": _EN,
        },
    ),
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


def _download(url, path, sha256, progress):
    check = hashlib.sha256()
    with urllib.request.urlopen(url, timeout=60) as src, open(path, "wb") as out:
        total, done = int(src.headers.get("Content-Length") or 0), 0
        while chunk := src.read(1 << 18):
            out.write(chunk)
            check.update(chunk)
            done += len(chunk)
            progress(done, total)
    if check.hexdigest() != sha256:
        raise RuntimeError("the downloaded model is damaged, try again")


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
        _download(BASE + NAME.format(lang), packed, SHA256[lang], progress)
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


def translation(pair, progress=lambda done, total: None):
    """The folder of the model that translates `pair`, as in ("en", "es")."""
    revision, files = TRANSLATIONS[pair]
    name = "-".join(pair)
    folder = home() / "translate" / name
    if all((folder / f).is_file() for f in files):
        return folder
    folder.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=folder.parent) as tmp:
        new = Path(tmp) / name
        new.mkdir()
        for file, sha256 in files.items():
            # The first one is nearly all of it: the only one worth counting
            tell = progress if file == "model.bin" else lambda done, total: None
            _download(TRANSLATION.format(name, revision, file), new / file, sha256, tell)
        shutil.rmtree(folder, ignore_errors=True)
        new.rename(folder)
    return folder
