import os

import pytest

from gameart.utils.utils import _get_latest_csv_file


def test_no_files(tmp_path):
    (tmp_path / "not-a-file.csv").mkdir()
    with pytest.raises(FileNotFoundError):
        _get_latest_csv_file(tmp_path)


def test_latest_recording_by_modification_time_and_filter(tmp_path):
    first = tmp_path / "a.csv"
    second = tmp_path / "a[2].csv"
    first.touch()
    assert _get_latest_csv_file(tmp_path) == first
    second.touch()
    os.utime(first, (100, 100))
    os.utime(second, (50, 50))
    assert _get_latest_csv_file(tmp_path) == first
    assert _get_latest_csv_file(tmp_path, "[2]") == second
