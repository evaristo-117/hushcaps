"""The promises of PRIVACY.md. If one of these fails, do not change the test."""

import ast
import re
import subprocess
import sys
from pathlib import Path

import pytest

import hushcaps
from hushcaps import models, privacy

SOURCE = Path(hushcaps.__file__).parent
VOICE = Path(__file__).with_name("es.wav")
NETWORK = {"socket", "ssl", "http", "urllib", "urllib3", "requests", "httpx", "aiohttp",
           "ftplib", "smtplib", "websockets", "yt_dlp"}  # fmt: skip


def test_only_three_files_can_use_the_network():
    users = set()
    for path in SOURCE.glob("*.py"):
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            names = [a.name for a in node.names] if isinstance(node, ast.Import) else []
            if isinstance(node, ast.ImportFrom) and node.module:
                names.append(node.module)
            if any(n.split(".")[0] in NETWORK for n in names):
                users.add(path.name)
    assert users == {"models.py", "youtube.py", "lyrics.py"}


def test_nothing_connects_while_transcribing():
    models.get("es")
    code = """if True:
        import sys
        def watch(event, args):
            if event in ("socket.connect", "socket.getaddrinfo", "socket.sendto"):
                print("NETWORK", event, args, file=sys.stderr, flush=True)
        sys.addaudithook(watch)
        from hushcaps.cli import main
        sys.exit(main(["--file", sys.argv[1]]))"""
    done = subprocess.run([sys.executable, "-c", code, str(VOICE)], capture_output=True,
                          encoding="utf-8", timeout=120)  # fmt: skip
    assert done.returncode == 0, done.stderr
    assert done.stdout.strip()
    assert "NETWORK" not in done.stderr


def test_the_engine_has_no_way_to_send_telemetry():
    # The names of the library ONNX Runtime sends it with, and where it goes
    sender = re.compile(rb"events\.data\.microsoft\.com|OneCollector|Microsoft\.Applications\.Events",
                        re.IGNORECASE)  # fmt: skip
    seen = 0
    for path in privacy.engine_folder().iterdir():
        if path.suffix in (".dll", ".so", ".dylib", ".pyd"):
            seen += 1
            assert not sender.search(path.read_bytes()), path.name
    assert seen


def test_the_switch_works():
    code = "from hushcaps.privacy import no_telemetry; no_telemetry(); print('off')"
    done = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True)
    assert done.stdout.strip() == "off", done.stderr


def test_does_not_start_if_it_cannot_be_turned_off(monkeypatch, tmp_path):
    monkeypatch.setattr(privacy, "engine_folder", lambda: tmp_path)
    with pytest.raises(RuntimeError, match="telemetry"):
        privacy.no_telemetry()
