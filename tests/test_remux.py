import pytest
from pathlib import Path
from scripts.remux import remux


def test_remux_refuses_non_mkv(tmp_path):
    f = tmp_path / "x.mp4"
    f.write_text("x")
    with pytest.raises(SystemExit):
        remux(f)


def test_remux_refuses_overwrite(tmp_path):
    src = tmp_path / "a.mkv"
    src.write_text("x")
    (tmp_path / "a.mp4").write_text("y")
    with pytest.raises(SystemExit) as e:
        remux(src)
    assert "overwrite" in str(e.value).lower()


def test_remux_missing_input(tmp_path):
    with pytest.raises(SystemExit):
        remux(tmp_path / "nope.mkv")