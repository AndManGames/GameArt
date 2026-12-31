"""Regenerate the README from the same synthetic session as `gameart demo`."""

from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageOps

from gameart.draw.art import STYLES, render
from gameart.printing import Print
from gameart.session import demo_session

IMAGES = Path(__file__).resolve().parents[1] / "images"


def framed(art: Image.Image) -> Image.Image:
    mat = ImageOps.expand(art, 32, "#eeeae1")
    frame = ImageOps.expand(mat, 3, "#0e0e0c")
    frame = ImageOps.expand(frame, 10, "#242320")
    return ImageOps.expand(frame, 1, "#514f4c")


def gallery():
    session = demo_session()
    for style in STYLES:
        image = render(session, style, preview=1500)
        image.save(IMAGES / f"{style}.jpg", quality=90, optimize=True)

    w, h = 1920, 800
    y, x = np.mgrid[0:h, 0:w]
    light = 0.68 + 0.35 * np.exp(-((x - 700) ** 2 + (y + 60) ** 2) / 1150**2)
    light += np.random.default_rng(42).normal(0, 0.012, (h, w))
    wall = Image.fromarray((light[:, :, None] * [214, 208, 197]).astype(np.uint8))
    for center, style in [(397, "sumi"), (960, "aurora"), (1523, "atlas")]:
        poster = render(session, style, Print(300, 400), preview=1200)
        frame = framed(poster.resize((432, 576), Image.Resampling.LANCZOS))
        left, top = center - frame.width // 2, (h - frame.height) // 2 - 8
        for offset, blur, opacity in [(22, 23, 105), (7, 6, 135), (2, 1, 150)]:
            shadow = Image.new("L", wall.size)
            x0, y0 = left + offset // 2, top + offset
            ImageDraw.Draw(shadow).rectangle((x0, y0, x0 + frame.width, y0 + frame.height), opacity)
            wall.paste("#1d1915", (0, 0, w, h), shadow.filter(ImageFilter.GaussianBlur(blur)))
        wall.paste(frame, (left, top))
    wall.save(IMAGES / "gallery.jpg", quality=92, optimize=True)


if __name__ == "__main__":
    gallery()
