import json

from hushcaps import cli, lyrics


def test_the_lyrics_do_not_wait_for_a_model(monkeypatch, capsys):
    class Song:
        def __init__(self, **_):
            self.said = [{"song": {"title": "Storm"}}, {"at": 1.0, "running": True}]
            self.turns = 0

        def events(self):
            said, self.said = self.said, []
            return said

        def pace(self):
            self.turns += 1
            if self.turns > 6:
                raise KeyboardInterrupt
            return "playing"

        def due(self):
            return [("The storm came", {"words": []})] if self.turns == 5 else []

        def close(self):
            pass

        def move(self, seconds):
            return seconds

    def never(*_):
        raise AssertionError("no model is needed")

    monkeypatch.setattr(lyrics, "Lyrics", Song)
    monkeypatch.setattr(cli.models, "get", never)
    monkeypatch.setattr("sys.stdin", None)
    assert cli.main(["--json", "--only-lyrics"]) == 0
    told = [json.loads(x) for x in capsys.readouterr().out.splitlines()]
    assert {"song": {"title": "Storm"}} in told and {"source": "lyrics"} in told
    assert told[-1]["line"] == "The storm came"
