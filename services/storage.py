"""Pembersihan file unggahan dan hasil yang sudah lama."""
import time
from pathlib import Path


def cleanup_old_files(directories, max_age_hours: int) -> None:
    cutoff = time.time() - max_age_hours * 3600
    for directory in directories:
        directory = Path(directory)
        if not directory.is_dir():
            continue
        for item in directory.iterdir():
            try:
                if item.is_file() and item.name != ".gitkeep" and item.stat().st_mtime < cutoff:
                    item.unlink()
            except OSError:
                pass
