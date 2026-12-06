import json

from src.tmpdir_capsys import save_dict


def test_save_dict(tmp_path, capsys):
    filepath = tmp_path / "test.json"
    _dict = {"a": 1, "city": "N\u00fcrnberg"}

    save_dict(_dict, filepath)
    assert json.loads(filepath.read_text(encoding="utf-8")) == _dict
    assert capsys.readouterr().out == "saved\n"
