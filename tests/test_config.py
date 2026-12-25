import json
from pathlib import Path

from subtitula import cli, config


def test_nothing_saved(monkeypatch, tmp_path):
    monkeypatch.setenv("SUBTITULA_CONFIG", str(tmp_path / "no.json"))
    values = config.load()
    assert values["letters"] == 44
    assert values["youtube"] is False  # it goes online: only if somebody says so


def test_good_values_stay_and_bad_ones_do_not(monkeypatch, tmp_path, capsys):
    path = tmp_path / "config.json"
    monkeypatch.setenv("SUBTITULA_CONFIG", str(path))
    path.write_text(json.dumps({"look": "ai", "letters": 5, "youtube": "yes", "other": 1}))
    values = config.load()
    assert (values["look"], values["letters"], values["youtube"]) == ("ai", 44, False)
    assert "letters" in capsys.readouterr().err
    for text in ("{broken", "[1]"):
        path.write_text(text)
        assert config.load()["lang"] == "es"


def test_the_command_line_wins(monkeypatch, tmp_path):
    path = tmp_path / "config.json"
    monkeypatch.setenv("SUBTITULA_CONFIG", str(path))
    path.write_text(json.dumps({"letters": 30, "lang": "en"}))
    parser = cli._parser(config.load())
    assert parser.parse_args([]).letters == 30
    assert parser.parse_args(["--letters", "60"]).letters == 60
    assert parser.parse_args([]).lang == "en"


def test_the_drawings_come_with_the_program(capsys):
    assert cli.main(["--qml"]) == 0
    folder = Path(capsys.readouterr().out.strip())
    assert (folder / "Captions.qml").is_file()
