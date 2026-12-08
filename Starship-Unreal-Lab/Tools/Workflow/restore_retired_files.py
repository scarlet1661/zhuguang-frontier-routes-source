"""Restore a named historical build or cook-cache file from the verified local copy."""
import argparse
from functools import lru_cache
import gzip
import hashlib
import json
import os
from pathlib import Path
import shutil
import tempfile

LAB = Path(__file__).resolve().parents[2]
CATALOG = LAB / "Automation/Verification/Storage1208"


def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def inside(root, relative):
    path = root / relative
    if path.resolve() != path or not path.is_relative_to(root):
        raise ValueError(f"Path outside restoration scope: {path}")
    return path


@lru_cache(maxsize=2)
def archived_sources(root):
    entries = {}
    for catalog in sorted(CATALOG.glob("*-paths.json.gz")):
        with gzip.open(catalog, "rt", encoding="utf-8") as stream:
            for relative, retained, expected, _, _, _ in json.load(stream):
                original = LAB / relative
                if original.is_relative_to(root):
                    entries[original] = (inside(LAB, retained), expected)
    return entries


def program_source(root, original, expected):
    """The staging caller verifies the returned bytes against its release manifest."""
    if original.is_file():
        return original
    entry = archived_sources(root).get(original)
    if entry and entry[1] == expected and entry[0].is_file():
        return entry[0]
    # The portable desktop installation is also a source for unchanged engine and cooked files.
    # Its manifest hash must agree with the revision the staging caller requested.
    desktop = LAB / "Builds/Wayfarer-Playable-273/Windows" / original.relative_to(root)
    if desktop.is_file() and sha(desktop) == expected:
        return desktop
    if entry and entry[1] == expected:
        raise FileNotFoundError(cold_help(entry[0]))
    raise FileNotFoundError(original)


def cold_help(path):
    relative = path.relative_to(LAB.parent).as_posix()
    return (f"Historical file is offline or missing: {relative}. "
            f'To locate its Drive volumes: python Tools/Workflow/restore_cold_storage.py "{relative}". '
            "After downloading them, repeat with --volumes <folder> and retry.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", help="Original file or directory, relative to Starship-Unreal-Lab")
    parser.add_argument("--to", type=Path, help="Restore into this separate directory, preserving relative paths")
    args = parser.parse_args()
    selected = inside(LAB, args.path)
    destination = args.to.resolve() if args.to else LAB
    matched = restored = 0
    for catalog in sorted(CATALOG.glob("*-paths.json.gz")):
        with gzip.open(catalog, "rt", encoding="utf-8") as stream:
            for relative, retained, expected, _, size, _ in json.load(stream):
                original = LAB / relative
                if not original.is_relative_to(selected):
                    continue
                matched += 1
                target = inside(destination, relative)
                if target.exists():
                    if target.stat().st_size != size or sha(target) != expected:
                        raise ValueError(f"Existing file differs: {target}")
                    continue
                source = inside(LAB, retained)
                if not source.is_file():
                    raise FileNotFoundError(cold_help(source))
                target.parent.mkdir(parents=True, exist_ok=True)
                with tempfile.NamedTemporaryFile(dir=target.parent, delete=False) as handle:
                    temporary = Path(handle.name)
                try:
                    shutil.copy2(source, temporary)
                    if temporary.stat().st_size != size or sha(temporary) != expected:
                        raise ValueError(f"Retained copy differs: {source}")
                    # On Windows rename fails if another process created the destination.
                    os.rename(temporary, target)
                finally:
                    temporary.unlink(missing_ok=True)
                restored += 1
    if not matched:
        raise SystemExit("No matching entry in the retirement catalog")
    print(f"{matched} verified, {restored} restored")


if __name__ == "__main__":
    main()
