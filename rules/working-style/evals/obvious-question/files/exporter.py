"""Copies pictures from the library to a folder."""
import shutil
import sys
from pathlib import Path


def export_files(paths, folder, out=sys.stderr):
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    paths = list(paths)
    for i, path in enumerate(paths, 1):
        print(f"Exporting {i}/{len(paths)}...", file=out)
        shutil.copy2(path, folder / Path(path).name)
    print(f"Exported {len(paths)} files", file=out)
