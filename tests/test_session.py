import sys
from contextlib import nullcontext
from threading import Event
from types import SimpleNamespace

import numpy as np
import pytest

from gameart.inputs import mousetracker
from gameart.session import load_session


def test_legacy_indexed_csv_preserves_stops_and_signed_coordinates(tmp_path):
    path = tmp_path / "old.csv"
    path.write_text(",x-position,y-position\n0,-3,6\n1,-3,6\n2,4,0\n3,4,0\n", encoding="utf-8-sig")
    session = load_session(path)
    np.testing.assert_array_equal(session.points, [[-3, 6], [4, 0]])
    np.testing.assert_allclose(session.departed - session.arrived, [1 / 30, 1 / 30])
    assert session.duration == pytest.approx(0.1)


@pytest.mark.parametrize("data", ["", "0,nan,4", "1,2,inf", "0,5", "3,1,1\n2,4,5", '0,1,"oops'])
def test_invalid_samples(tmp_path, data):
    path = tmp_path / "bad.csv"
    path.write_text("time_ms,x-position,y-position\n" + data)
    with pytest.raises(ValueError):
        load_session(path)


def test_trim_clips_rests_without_mutating_the_recording(tmp_path):
    path = tmp_path / "trim.csv"
    path.write_text("time_ms,x-position,y-position\n100,0,0\n1100,0,0\n2100,1,1\n3100,1,1\n")
    session = load_session(path)
    selected = session.trimmed(0.5, 0.8)
    np.testing.assert_allclose(selected.departed - selected.arrived, [0.5, 0.2])
    assert session.duration == 3
    with pytest.raises(ValueError, match="Trim"):
        session.trimmed(2, 1)
    with pytest.raises(ValueError, match="No samples"):
        session.trimmed(1.2, 1.2)


def test_record_stop_restart_and_protect_original(monkeypatch, tmp_path):
    stop = Event()
    points = iter([(100, 40), (101, -5), (101, -5)])

    def position():
        point = next(points)
        if point[0] == 101:
            stop.set()
        return point

    monkeypatch.setattr(mousetracker, "mouse_source", lambda raw: nullcontext(position))
    first = mousetracker.record(tmp_path / "first.csv", stop)
    stop.clear()
    second = mousetracker.record(tmp_path / "second.csv", stop)
    with pytest.raises(FileExistsError):
        mousetracker.record(first, stop)
    assert first.read_text().splitlines()[0] == "time_ms,x-position,y-position"
    np.testing.assert_array_equal(load_session(first).points, [[100, -40], [101, 5]])
    np.testing.assert_array_equal(load_session(second).points, [[101, 5]])


def test_timed_recording_uses_elapsed_time(monkeypatch, tmp_path):
    ticks = iter([0, 0, 0, 0.01, 0.01, 0.2])
    monkeypatch.setattr(mousetracker, "mouse_source", lambda raw: nullcontext(lambda: (1, 2)))
    monkeypatch.setattr(mousetracker, "time", SimpleNamespace(monotonic=lambda: next(ticks)))
    path = mousetracker.record(tmp_path / "timer.csv", Event(), seconds=0.1, fps=100)
    assert load_session(path).duration == pytest.approx(0.01)


@pytest.mark.parametrize("args", [{"fps": 0}, {"fps": 241}, {"seconds": -1}, {"seconds": np.nan}])
def test_record_limits_before_mouse_access(tmp_path, args):
    with pytest.raises(ValueError):
        mousetracker.record(tmp_path / "test.csv", Event(), **args)


@pytest.mark.skipif(sys.platform != "win32", reason="Windows raw input message layout")
def test_relative_input_only_uses_mouse_deltas_and_unregisters(monkeypatch):
    from gameart.inputs import windows

    registrations = []
    packets = iter([(12, -9, 0), (600, 500, 1), None, None])

    class FakeUser:
        def CreateWindowExW(self, *args):
            return 123

        def RegisterRawInputDevices(self, device, count, size):
            registrations.append((device._obj.usage, device._obj.flags))
            return True

        def PeekMessageW(self, *args):
            self.packet = next(packets)
            return self.packet is not None

        def GetRawInputData(self, handle, kind, packet, size, header):
            mouse = packet._obj
            mouse.dx, mouse.dy, mouse.flags = self.packet
            return size._obj.value

        def DispatchMessageW(self, message):
            pass

        def DestroyWindow(self, hwnd):
            assert hwnd == 123

    monkeypatch.setattr(windows, "user", FakeUser())
    with windows.relative_mouse() as position:
        assert position() == (12, -9)
        assert position() == (12, -9)
    assert registrations == [(2, windows.RIDEV_INPUTSINK), (2, windows.RIDEV_REMOVE)]
