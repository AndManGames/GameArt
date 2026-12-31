"""Poll a single mouse source and stream timestamped positions to disk."""

import csv
import math
import sys
import time
from contextlib import contextmanager
from pathlib import Path
from threading import Event

from gameart.session import COLUMNS


@contextmanager
def mouse_source(raw: bool):
    if sys.platform == "win32":
        from gameart.inputs.windows import cursor, relative_mouse

        if raw:
            with relative_mouse() as position:
                yield position
        else:
            yield cursor
    elif raw:
        raise ValueError("Raw mouse input is only available on Windows.")
    else:
        try:
            from pynput.mouse import Controller

            mouse = Controller()
        except ImportError as error:
            raise RuntimeError(
                "Cannot access the mouse. Check desktop permissions or X11."
            ) from error
        yield lambda: mouse.position


def record(
    path: Path,
    stop: Event,
    *,
    fps: int = 60,
    seconds: float | None = None,
    raw: bool = False,
) -> Path:
    if not 1 <= fps <= 240:
        raise ValueError("Sampling rate must be between 1 and 240 Hz.")
    if seconds is not None and not (math.isfinite(seconds) and seconds > 0):
        raise ValueError("Duration must be a positive number of seconds.")
    if path.suffix.lower() != ".csv":
        raise ValueError("Recordings must use a .csv filename.")
    path.parent.mkdir(parents=True, exist_ok=True)
    with mouse_source(raw) as position, path.open("x", newline="", encoding="utf-8") as stream:
        writer = csv.writer(stream)
        writer.writerow(COLUMNS)
        start = deadline = time.monotonic()
        try:
            while not stop.is_set():
                elapsed = time.monotonic() - start
                if seconds is not None and elapsed >= seconds:
                    break
                x, y = position()
                writer.writerow((round(elapsed * 1000, 3), x, -y))
                deadline += 1 / fps
                now = time.monotonic()
                if deadline < now:
                    deadline = now + 1 / fps
                stop.wait(max(0, deadline - now))
        except KeyboardInterrupt:
            # Ctrl+C is the normal CLI stop action. Closing the file flushes the last rows.
            pass
    return path
