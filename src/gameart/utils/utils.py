from pathlib import Path


def _get_latest_csv_file(path: Path, filter: str = "") -> Path:
    """Return the most recently modified matching recording."""
    files = (p for p in path.glob("*.csv") if p.is_file() and filter in p.name)
    latest = max(files, key=lambda p: p.stat().st_mtime_ns, default=None)
    if latest is None:
        raise FileNotFoundError(f"No matching recording in {path}")
    return latest
