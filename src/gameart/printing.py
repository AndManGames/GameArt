"""Physical print sizes describe the visible face, never the canvas sides."""

import math
from dataclasses import dataclass
from pathlib import Path
from tempfile import NamedTemporaryFile

from PIL import Image, ImageCms, ImageOps

FORMATS = {
    "A4": (297, 210),
    "A3": (420, 297),
    "A2": (594, 420),
    "A1": (841, 594),
    "30x20": (300, 200),
    "45x30": (450, 300),
    "60x40": (600, 400),
    "75x50": (750, 500),
    "90x60": (900, 600),
    "40x40": (400, 400),
    "80x45": (800, 450),
}


@dataclass(frozen=True)
class Print:
    width_mm: float = 600
    height_mm: float = 400
    dpi: int = 300
    wrap_mm: float = 0

    def __post_init__(self):
        if not (72 <= self.dpi <= 600 and 0 <= self.wrap_mm <= 100):
            raise ValueError("Choose 72–600 dpi and a wrap of 0–100 mm.")
        if not all(50 <= edge <= 3000 for edge in (self.width_mm, self.height_mm)):
            raise ValueError("Each side must be between 50 and 3000 mm.")
        if self.wrap_mm >= min(self.width_mm, self.height_mm):
            raise ValueError("Wrap must be smaller than the shortest edge.")
        if max(self.face) > min(self.face) * 4:
            raise ValueError("Choose an aspect ratio of at most 4:1.")
        if math.prod(self.size) > 85_000_000:
            raise ValueError("Print exceeds 85 megapixels. Reduce the size or dpi.")

    @property
    def face(self) -> tuple[int, int]:
        return round(self.width_mm * self.dpi / 25.4), round(self.height_mm * self.dpi / 25.4)

    @property
    def wrap(self) -> int:
        return round(self.wrap_mm * self.dpi / 25.4)

    @property
    def size(self) -> tuple[int, int]:
        w, h = self.face
        return w + 2 * self.wrap, h + 2 * self.wrap


DEFAULT_PRINT = Print()


def mirror_edges(image: Image.Image, border: int) -> Image.Image:
    if not border:
        return image
    w, h = image.size
    out = Image.new(image.mode, (w + 2 * border, h + 2 * border))
    out.paste(image, (border, border))
    out.paste(ImageOps.mirror(image.crop((0, 0, border, h))), (0, border))
    out.paste(ImageOps.mirror(image.crop((w - border, 0, w, h))), (w + border, border))
    out.paste(ImageOps.flip(out.crop((0, border, out.width, 2 * border))), (0, 0))
    out.paste(ImageOps.flip(out.crop((0, h, out.width, h + border))), (0, h + border))
    return out


def save_png(image: Image.Image, path: Path, dpi: int) -> Path:
    if path.suffix.lower() != ".png":
        raise ValueError("Output must be a .png file.")
    path.parent.mkdir(parents=True, exist_ok=True)
    profile = ImageCms.ImageCmsProfile(ImageCms.createProfile("sRGB"))
    with NamedTemporaryFile(dir=path.parent, delete=False) as stream:
        temporary = Path(stream.name)
    try:
        image.save(temporary, format="PNG", dpi=(dpi, dpi), icc_profile=profile.tobytes())
        temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)
    return path
