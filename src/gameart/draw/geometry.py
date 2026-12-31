"""Compose a recording in units of the print's short edge, independent of DPI."""

from dataclasses import dataclass

import numpy as np
from PIL import Image

from gameart.session import Session


@dataclass(frozen=True)
class Composition:
    points: np.ndarray
    dwell: np.ndarray
    strokes: list[np.ndarray]
    field: Image.Image


def _smooth(values: np.ndarray, sigma: float) -> np.ndarray:
    radius = int(np.ceil(3 * sigma))
    weights = np.exp(-0.5 * (np.arange(-radius, radius + 1) / sigma) ** 2)
    padded = np.pad(values, ((radius, radius), (0, 0)), mode="edge")
    return np.stack([np.convolve(v, weights / weights.sum(), "valid") for v in padded.T], axis=1)


def _density(points: np.ndarray, dwell: np.ndarray, bounds: np.ndarray) -> Image.Image:
    # Every visit contributes, including paths not selected for fine line work.
    w, h = np.rint(bounds * 300).astype(int)
    x, y = np.floor(points * 300).astype(int).T
    visits = np.bincount(y * w + x, weights=1 + 8 * dwell, minlength=w * h).reshape(h, w)
    visits = np.log1p(visits)
    field = np.zeros_like(visits)
    for sigma, weight in [(5, 0.26), (14, 0.46), (32, 0.28)]:
        blur = _smooth(_smooth(visits, sigma).T, sigma).T
        field += weight * blur / blur.max()
    field = np.log1p(6 * field) / np.log1p(6 * field.max())
    return Image.fromarray(field.astype(np.float32))


def _gestures(points: np.ndarray, breaks: np.ndarray, edition: int) -> list[np.ndarray]:
    # Split long continuous moves into sweeps. Stratified arc-length sampling
    # keeps the beginning, middle and end of multi-hour sessions represented.
    step = np.linalg.norm(np.diff(points, axis=0), axis=1)
    distance = np.r_[0, np.cumsum(step)]
    cut = breaks | (np.diff(np.floor(distance / 2.4)) > 0)
    starts = np.r_[0, np.flatnonzero(cut) + 1]
    ends = np.r_[starts[1:] - breaks[starts[1:] - 1], len(points) - 1]
    lengths = distance[ends] - distance[starts]
    keep = lengths > min(0.035, lengths.max() * 0.2)
    candidates = np.flatnonzero(keep)
    budget = 12
    if len(candidates) > budget:
        total = np.cumsum(lengths[keep])
        phase = 0.5 if edition == 1 else np.random.default_rng(edition).random(budget)
        targets = (np.arange(budget) + phase) * total[-1] / budget
        candidates = candidates[np.unique(np.searchsorted(total, targets))]

    strokes = []
    for index in candidates:
        a, b = starts[index], ends[index]
        arc = distance[a : b + 1]
        grid = np.linspace(arc[0], arc[-1], max(12, round(lengths[index] * 260)))
        path = np.column_stack([np.interp(grid, arc, v) for v in points[a : b + 1].T])
        strokes.append(_smooth(path, min(10, len(grid) / 9)))
    return strokes


def compose(session: Session, size: tuple[int, int], edition: int = 1) -> Composition:
    bounds = np.array(size) / min(size)
    points = session.points * [1, -1]
    if not np.ptp(points, axis=0).any():
        raise ValueError("No movement recorded. For a locked cursor try Windows raw input.")
    if (bounds[0] < bounds[1]) != (np.ptp(points[:, 0]) < np.ptp(points[:, 1])):
        points = points[:, ::-1] * [-1, 1]
    span = np.ptp(points, axis=0)
    scale = np.min((bounds - 0.24) / np.maximum(span, 1e-12))
    points = (points - points.min(axis=0) - span / 2) * scale + bounds / 2
    dwell = np.minimum(session.departed - session.arrived, 2.0)
    intervals = session.arrived[1:] - session.departed[:-1]
    # A one-second interval is normal for a 1 Hz capture, not a discontinuity.
    breaks = intervals > max(0.5, 3 * np.median(intervals))
    # Keep very short moves between rests: menu-heavy sessions would otherwise disappear.
    if np.count_nonzero(dwell >= 0.25) < len(points) / 4:
        breaks |= dwell[:-1] >= 0.25
    strokes = _gestures(points, breaks, edition)
    return Composition(points, dwell, strokes, _density(points, dwell, bounds))
