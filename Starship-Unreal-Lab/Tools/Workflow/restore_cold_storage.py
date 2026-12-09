"""List the Drive volumes for an archived project path, or restore a verified copy."""
import argparse
import gzip
import hashlib
import json
import mmap
import os
from pathlib import Path
import shutil
import tempfile

ROOT = Path(__file__).resolve().parents[3]
CATALOG = ROOT / "Starship-Unreal-Lab/Automation/Verification/Storage1208/cloud"
STREAM_VOLUMES = Path("G:/我的云端硬盘/AI/逐光·历史构建与冷备 2026-12")


def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def load_catalog(kind):
    return json.loads(gzip.decompress((CATALOG / (kind + "-index.json.gz")).read_bytes()))


def materialize(index, rows, volumes, destination=None):
    """Reassemble each original byte stream; a missing destination is a hash-only restore."""
    required = {index["blocks"][j][0] for row in rows for j in row["seq"]}
    with tempfile.TemporaryDirectory(prefix="wayfarer-restore-") as directory:
        spool = Path(directory) / "volume-data"
        with spool.open("w+b") as data:
            offsets = {}
            for i in sorted(required):
                name, expected, size = index["volumes"][i]
                part = volumes / name
                if part.stat().st_size != size or sha(part) != expected:
                    raise ValueError(f"Volume differs: {part}")
                offsets[i] = data.tell()
                with gzip.open(part, "rb") as source:
                    shutil.copyfileobj(source, data, length=1024 * 1024)
            data.flush()
            with mmap.mmap(data.fileno(), 0, access=mmap.ACCESS_READ) as mapped:
                restore_rows(index, rows, destination, offsets, mapped)


def restore_rows(index, rows, destination, offsets, mapped):
    for row in rows:
        target = destination / row["paths"][0] if destination is not None else None
        temporary = None
        if target:
            if not target.resolve().is_relative_to(destination.resolve()) or target.is_symlink():
                raise ValueError(target)
            target.parent.mkdir(parents=True, exist_ok=True)
            if target.exists():
                if sha(target) == row["sha256"]:
                    continue
                raise FileExistsError(target)
            temporary = tempfile.NamedTemporaryFile(dir=target.parent, delete=False)
        try:
            h = hashlib.sha256()
            size = 0
            for j in row["seq"]:
                v, start, length = index["blocks"][j]
                begin = offsets[v] + start
                block = mapped[begin:begin + length]
                h.update(block)
                size += len(block)
                if temporary:
                    temporary.write(block)
            if size != row["bytes"] or h.hexdigest() != row["sha256"]:
                raise ValueError(f"Restored file differs: {row['paths'][0]}")
            if temporary:
                temporary.close()
                os.rename(temporary.name, target)
        finally:
            if temporary:
                temporary.close()
                Path(temporary.name).unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", help="Original path, relative to the game workspace")
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--volumes", type=Path, help="Folder containing the listed Drive downloads")
    source.add_argument("--stream", action="store_const", dest="volumes", const=STREAM_VOLUMES,
                        help="Read the required volumes directly from this PC's Google Drive mount")
    parser.add_argument("--to", type=Path, default=ROOT, help="Optional separate restore root")
    args = parser.parse_args()
    if args.volumes is not None and not args.volumes.is_dir():
        parser.error(f"Archive folder unavailable: {args.volumes}. Check Drive or pass --volumes.")
    path = Path(args.path).as_posix()
    receipt = CATALOG / "drive-verified.json"
    receipts = json.loads(receipt.read_text()) if receipt.exists() else {}
    for catalog in sorted(CATALOG.glob("*-index.json.gz")):
        index = load_catalog(catalog.name.split("-index.")[0])
        for item in index["rows"]:
            if path not in item["paths"]:
                continue
            required = sorted({index["blocks"][j][0] for j in item["seq"]})
            if args.volumes is None:
                for v in required:
                    name = index["volumes"][v][0]
                    info = receipts.get(name)
                    print(name, "https://drive.google.com/open?id=" + info["id"] if info else
                          "https://drive.google.com/drive/folders/1gHJyhmfuX86zn0AkbWvSZckCe9Z-4TDQ")
            else:
                materialize(index, [dict(item, paths=[path])], args.volumes, args.to.resolve())
                print("Restored and verified", item["sha256"], path)
            return
    parser.error("Path has no cloud entry")


if __name__ == "__main__":
    main()
