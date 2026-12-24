"""Copies a folder of pictures into the library."""
import shutil
import sys
from pathlib import Path


def import_files(paths, library, out=sys.stderr):
    library = Path(library)
    library.mkdir(parents=True, exist_ok=True)
    paths = list(paths)
    for path in paths:
        print("Importing...", file=out)
        shutil.copy2(path, library / Path(path).name)
    print(f"Imported {len(paths)} files", file=out)
