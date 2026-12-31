"""Convenience API. Only the legacy record-then-draw shortcut retains file state."""

from datetime import datetime
from pathlib import Path
from threading import Event

from gameart.draw.art import render
from gameart.FileHandler import FileHandlerSingleton
from gameart.inputs.mousetracker import record
from gameart.printing import DEFAULT_PRINT, Print, save_png
from gameart.session import load_session


def recording_name() -> str:
    return f"mousetracker_{datetime.now():%Y-%m-%d_%H-%M-%S_%f}.csv"


def record_mouse(
    output: str | Path | None = None,
    *,
    fps: int = 60,
    seconds: float | None = None,
    raw: bool = False,
    stop: Event | None = None,
) -> Path:
    """Record until Ctrl+C, the time limit, or the supplied stop event."""
    files = FileHandlerSingleton()
    path = Path(output) if output else files.output_path / recording_name()
    saved = record(path, stop or Event(), fps=fps, seconds=seconds, raw=raw)
    files.csv_file = str(saved.absolute())
    return saved


def draw_mouse_tracks(
    csv_file: str | Path = "",
    *,
    output: str | Path | None = None,
    style: str = "aurora",
    spec: Print = DEFAULT_PRINT,
    edition: int = 1,
    trim: tuple[float, float] = (0, 0),
) -> Path:
    """Render a recording or reuse the most recent record_mouse() result."""
    files = FileHandlerSingleton()
    if not csv_file and not files.csv_file:
        raise ValueError("Select a CSV recording first.")
    source = files.output_path / (csv_file or files.csv_file)
    name = f"gameart_{source.stem}_{style}_{edition}.png"
    path = Path(output) if output else files.output_path / "gameart_images" / name
    if path.resolve() == source.resolve():
        raise ValueError("Choose a different output path from the recording.")
    image = render(load_session(source).trimmed(*trim), style, spec, edition=edition)
    return save_png(image, path, spec.dpi)


def start_gui() -> None:
    from gameart.gui import start

    start()
