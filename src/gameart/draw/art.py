"""High resolution filament, ink and relief prints. No display or global RNG required."""

import aggdraw
import numpy as np
from PIL import Image

from gameart.draw.geometry import Composition, compose
from gameart.printing import DEFAULT_PRINT, Print, mirror_edges
from gameart.session import Session

STYLES = ("aurora", "sumi", "atlas", "ember")


def _threads(draw, path, unit, count, rng, ink):
    # A rotating brush opens into a fan and folds back on itself. Neighbouring
    # fibres share a phase, so the strands form a ribbon, not independent jitter.
    t = np.linspace(0, 1, len(path))
    length = len(path) / 260
    phase = t * length * 9 + rng.uniform(0, 2 * np.pi)
    width = min(0.096, length * 0.21) * (0.25 + 0.75 * np.sin(t * np.pi) ** 0.6)
    for i, f in enumerate(np.linspace(-1, 1, count)):
        angle = phase + 0.46 * f
        offset = np.column_stack((np.cos(angle), np.sin(angle * 0.73)))
        curve = path + offset * (width * f)[:, None]
        if ink:
            thickness = rng.uniform(0.0004, 0.0038) * (1.1 - abs(f) * 0.9)
            alpha = rng.integers(45, 205)
        else:
            thickness = rng.uniform(0.00032, 0.0011)
            alpha = rng.integers(30, 105)
        if i % 13 == 0:
            alpha = 210
        pen = aggdraw.Pen(255, unit * thickness, int(alpha))
        draw.line((curve * unit).ravel().tolist(), pen)


def _marks(scene: Composition, size, style, rng) -> Image.Image:
    unit = min(size)
    ink = style == "sumi"
    layer = Image.new("L", size)
    draw = aggdraw.Draw(layer)
    length = sum(map(len, scene.strokes)) / 260
    count = int(np.clip(490 / max(1, length), 12, 80))
    for path in scene.strokes:
        if style != "atlas":
            _threads(draw, path, unit, count, rng, ink)
        else:
            draw.line((path * unit).ravel().tolist(), aggdraw.Pen(255, unit * 0.0009, 95))

    # Dry pigment and motes follow the recorded route, not a random sky.
    n = 1600 if ink else 3200
    centers = scene.points[rng.integers(len(scene.points), size=n)]
    scatter = rng.normal(size=(n, 2)) * rng.exponential(0.041, (n, 1))
    for (x, y), r, a in zip(
        (centers + scatter) * unit,
        unit * (0.00024 + rng.exponential(0.00065, n)),
        rng.integers(40, 211, n),
        strict=True,
    ):
        draw.ellipse((x - r, y - r, x + r, y + r), None, aggdraw.Brush(255, int(a)))
    draw.flush()
    return layer


def _shade(style, x, y, field, mark):
    # Work in bands: a 300 dpi A1 print must not require several full-size float RGB buffers.
    tone = field[..., None]
    lines = mark[..., None]
    if style == "sumi":
        paper = np.array([249, 242, 225], np.float32)
        return paper - (lines + (1 - lines) * tone**2 * 0.36) * [227, 222, 200]
    if style == "atlas":
        # Contours are evaluated at output resolution with a bevel on the uphill side.
        height = (tone * 18) % 1
        slope = np.hypot(*np.gradient(field, axis=(0, 1)))[..., None] * 18
        width = np.hypot(0.048, 0.55 * slope)
        distance = (height + 0.4) % 1 - 0.5
        ridge = np.exp(-((distance / width) ** 2)) * (0.048 / width) * np.minimum(1, tone * 10)
        base = [5, 23, 35] + tone * [17, 107, 103] + tone**4 * [182, 91, 29]
        return base * (0.78 + 0.22 * height) + (ridge * 0.7 + lines) * [230, 194, 117]
    mix = (0.5 + 0.48 * np.cos(6 * x + 3.8 * y + 2.5 * field))[..., None]
    if style == "ember":
        base, cold, warm = [17, 9, 20], [211, 38, 42], [255, 164, 47]
    else:
        base, cold, warm = [5, 10, 28], [15, 215, 226], [179, 69, 244]
    hue = mix * warm + (1 - mix) * cold
    light = lines**0.78 * 1.12 + tone**1.8 * 0.42
    return base + hue * light + light**2.6 * [85, 68, 51]


def _rests(image, scene, style):
    unit = min(image.size)
    draw = aggdraw.Draw(image)
    color = {"sumi": "#dc3722", "atlas": "#ffdc8a", "aurora": "#ffbd84", "ember": "#ffe3bd"}[style]
    stops = np.flatnonzero(scene.dwell >= 0.2)
    for index in stops[np.argsort(scene.dwell[stops])[-7:]]:
        x, y = scene.points[index] * unit
        r = (0.002 + 0.005 * np.sqrt(scene.dwell[index])) * unit
        if style == "sumi":
            r *= 3
        draw.ellipse((x - r, y - r, x + r, y + r), None, aggdraw.Brush(color, 235))
        r *= 2.25
        draw.ellipse((x - r, y - r, x + r, y + r), aggdraw.Pen(color, unit * 0.0008, 170))
    draw.flush()


def render(
    session: Session,
    style: str = "aurora",
    spec: Print = DEFAULT_PRINT,
    *,
    preview: int | None = None,
    edition: int = 1,
) -> Image.Image:
    """Render the same composition at preview or print resolution."""
    if style not in STYLES:
        raise ValueError(f"Unknown style: {style}")
    if not 1 <= edition <= 99:
        raise ValueError("Edition must be between 1 and 99.")
    if preview is not None and preview < 64:
        raise ValueError("Preview must be at least 64 px.")
    scale = min(1, preview / max(spec.size)) if preview else 1
    w, h = size = tuple(round(edge * scale) for edge in spec.face)
    scene = compose(session, spec.face, edition)
    marks = _marks(scene, size, style, np.random.default_rng(15 + edition))
    result = Image.new("RGB", size)
    rng = np.random.default_rng(18)
    x = np.arange(w, dtype=np.float32) / w
    for start in range(0, h, 128):
        # One pixel of overlap for the contour gradient, discarded after shading.
        top, bottom = max(0, start - 1), min(start + 129, h)
        y = np.arange(top, bottom, dtype=np.float32)[:, None] / h
        box = (0, top * scene.field.height / h, scene.field.width, bottom * scene.field.height / h)
        band = scene.field.resize((w, bottom - top), Image.Resampling.BICUBIC, box=box)
        field = np.clip(np.asarray(band), 0, 1)
        mark = np.asarray(marks.crop((0, top, w, bottom)), dtype=np.float32) / 255
        rgb = _shade(style, x, y, field, mark)[start - top : start - top + 128]
        rgb += rng.normal(0, 2.6 if style == "sumi" else 1.65, (len(rgb), w, 1))
        result.paste(Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8)), (0, start))
    del marks
    _rests(result, scene, style)
    return mirror_edges(result, round(spec.wrap * scale))
