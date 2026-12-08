"""Frozen cooked galley content approved over the installed B berth wall."""
from pathlib import PurePosixPath
try:
    from .builds import digest, load, safe
except ImportError:
    from builds import digest, load, safe

SELECTION = "Automation/Evidence/K01Galley809/selection.json"
SELECTION_SHA = "f365d674cf7feec6ca6f77ca1c2f262f2e2aa2df61708e902470d085d1766423"
FINAL_MOUNT = "Automation/Evidence/K01BeddingStudy/berth-reading-zone-b-pillow-joint/mounted/files.json"
MOUNT_SHA = "95b61e90c6dd19c05c8686b8780e680c1b5e64b033e63fa85f33471046648628"


def release_files(root):
    manifest_path = safe(root / SELECTION, root)
    if digest(manifest_path) != SELECTION_SHA:
        raise ValueError("Galley selection changed")
    manifest = load(manifest_path)
    if (manifest["baselineVersion"] != 808 or manifest["sourceMountSha256"] != MOUNT_SHA
            or digest(root / FINAL_MOUNT) != MOUNT_SHA):
        raise ValueError("Expected installed MAIN808 as the galley baseline")
    out = {}
    for name, row in manifest["files"].items():
        dest = PurePosixPath(name)
        src = safe(root / row["path"], root)
        if (dest.parent.as_posix() != "WayfarerCandidate/Content/Paks"
                or dest.as_posix() != name or dest.suffix not in (".pak",".utoc",".ucas")
                or not src.is_relative_to(root / "Automation/Evidence") or digest(src) != row["sha256"]):
            raise ValueError("Invalid selected galley package: " + name)
        out[name] = src, row["sha256"]
    if not out:
        raise ValueError("Empty galley release")
    return out
