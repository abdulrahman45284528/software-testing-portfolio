import json

import pytest

from src.tmpdir_capsys import save_dict


@pytest.fixture(params=[False, True], ids=["new-file", "existing-file"])
def filepath(tmp_path, request):
    filepath = tmp_path / "test.json"
    if request.param:
        filepath.write_bytes(b'{ "previous": "longer synthetic content to replace" }\r\n')
    return filepath


@pytest.fixture(params=["unsupported-value", "unsupported-key", "circular-reference"])
def invalid_dict(request):
    if request.param == "unsupported-value":
        return {"items": [1, {2, 3}]}, TypeError
    if request.param == "unsupported-key":
        return {"valid": 1, ("tuple", "key"): 2}, TypeError
    circular = {}
    circular["self"] = circular
    return circular, ValueError


def test_save_dict(filepath, capsys):
    _dict = {"a": 1, "city": "N\u00fcrnberg"}

    assert save_dict(_dict, filepath) is None
    content = filepath.read_text(encoding="utf-8")
    assert json.loads(content) == _dict
    assert "N\u00fcrnberg" in content
    assert capsys.readouterr().out == "saved\n"


def test_serialization_failure_preserves_destination(filepath, invalid_dict, capsys):
    data, error = invalid_dict
    original = filepath.read_bytes() if filepath.exists() else None

    with pytest.raises(error):
        save_dict(data, filepath)

    if original is None:
        assert not filepath.exists()
    else:
        assert filepath.read_bytes() == original
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == ""


def test_open_failure_does_not_report_success(tmp_path, capsys):
    filepath = tmp_path / "missing-directory" / "test.json"

    with pytest.raises(FileNotFoundError):
        save_dict({"a": 1}, filepath)

    assert not filepath.exists()
    assert capsys.readouterr().out == ""
