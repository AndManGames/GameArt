"""Local recording format. Both CSV generations use a Cartesian (upward) y axis."""

import csv
import math
from array import array
from dataclasses import dataclass
from pathlib import Path

import numpy as np

COLUMNS = ("time_ms", "x-position", "y-position")


@dataclass(frozen=True)
class Session:
    # One row per visit, not per polling tick. Time is in seconds.
    points: np.ndarray
    arrived: np.ndarray
    departed: np.ndarray

    @property
    def duration(self) -> float:
        return float(self.departed[-1] - self.arrived[0])

    def trimmed(self, start: float, end: float) -> "Session":
        """Remove seconds from either end without altering the source recording."""
        if start == end == 0:
            return self
        if not (start >= 0 and end >= 0 and start + end < self.duration):
            raise ValueError("Trim times must be non-negative and leave part of the recording.")
        left, right = self.arrived[0] + start, self.departed[-1] - end
        first = self.departed.searchsorted(left)
        last = self.arrived.searchsorted(right, side="right")
        if last <= first:
            raise ValueError("No samples in the selected time range.")
        return Session(
            self.points[first:last],
            np.maximum(left, self.arrived[first:last]),
            np.minimum(right, self.departed[first:last]),
        )


def load_session(path: Path) -> Session:
    """Read new recordings and indexed 30 Hz CSVs from GameArt 0.1."""
    samples = array("d")
    previous = None
    last_time = -1.0
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.reader(stream, strict=True)
        try:
            header = next(reader, [])
            if not set(COLUMNS[1:]).issubset(header):
                raise ValueError("Expected CSV columns x-position and y-position.")
            x, y = (header.index(name) for name in COLUMNS[1:])
            clock = header.index(COLUMNS[0]) if COLUMNS[0] in header else None
            for i, row in enumerate(reader):
                if not row:
                    continue
                try:
                    point = float(row[x]), float(row[y])
                    t = float(row[clock]) / 1000 if clock is not None else i / 30
                    if not (
                        0 <= t <= 1e10 and t >= last_time and all(abs(v) <= 1e10 for v in point)
                    ):
                        raise ValueError
                except (IndexError, ValueError) as error:
                    raise ValueError(
                        f"Invalid coordinates or time on line {reader.line_num}."
                    ) from error
                if point == previous:
                    samples[-1] = t
                else:
                    samples.extend((*point, t, t))
                    previous = point
                last_time = t
        except csv.Error as error:
            raise ValueError(f"Malformed CSV near line {reader.line_num}.") from error
    if not samples:
        raise ValueError("This recording has no samples.")
    data = np.frombuffer(samples, dtype=np.float64).reshape(-1, 4)
    return Session(data[:, :2], data[:, 2], data[:, 3])


def demo_session() -> Session:
    """A reproducible, synthetic series of sweeps, aim corrections and rests."""
    rng = np.random.default_rng(42)
    t = np.linspace(0, 7.8 * math.pi, 1100)
    x = 660 * np.sin(t) + 115 * np.sin(3.2 * t + 0.8)
    y = 265 * np.sin(2 * t + 0.24) + 148 * np.cos(1.43 * t) + 90 * np.sin(t)
    points = np.column_stack((x, y))
    for axis in points.T:
        axis += np.interp(t, t[::14], rng.normal(0, 13, len(t[::14])))
    rests = np.zeros_like(t)
    rests[[59, 186, 330, 521, 709, 912, 1082]] = (0.5, 0.3, 0.9, 0.4, 1.1, 0.3, 0.7)
    end = np.arange(len(t)) / 60 + rests.cumsum()
    return Session(points, end - rests, end)
