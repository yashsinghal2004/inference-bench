import json

from inference_bench.bench.redact import redact_tree

HOME = "C:\\Users\\Some Person"


def test_every_spelling_of_the_home_path_is_removed(tmp_path) -> None:
    (tmp_path / "a.json").write_text(json.dumps({"cmd": HOME + "\\x\\py.exe"}))
    (tmp_path / "b.txt").write_text(f"{HOME}\\y and C:/Users/Some Person/z")
    assert redact_tree(tmp_path, HOME) == 2
    combined = "".join(p.read_text() for p in tmp_path.iterdir())
    assert "Some Person" not in combined
    assert json.loads((tmp_path / "a.json").read_text())["cmd"].startswith("~")
