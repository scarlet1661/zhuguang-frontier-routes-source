"""The reviewed program files for the K-01 bedside wall over desktop MAIN786."""
from pathlib import PurePosixPath

try:
    from .builds import digest, load, safe
except ImportError:
    from builds import digest, load, safe

SELECTION = "Automation/Evidence/K01Berth808/selection.json"
STUDY = "Automation/Evidence/K01BeddingStudy/berth-reading-zone-b-pillow-joint"
MOUNT_SHA = "95b61e90c6dd19c05c8686b8780e680c1b5e64b033e63fa85f33471046648628"
SELECTION_SHA = "2eba62b35402a44672773d51c254fe4c398f136e29b4e16e89c0f197adea7986"


def release_files(root):
    selection = safe(root / SELECTION, root)
    if digest(selection) != SELECTION_SHA:
        raise ValueError("The K-01 wall selection differs from the reviewed release.")
    manifest = load(selection)
    mount = root / STUDY / "mounted/files.json"
    if (manifest["baselineVersion"] != 786 or manifest["sourceMountSha256"] != MOUNT_SHA
            or digest(mount) != MOUNT_SHA):
        raise ValueError("Expected the photographed pillow-side revision on MAIN786.")
    files = {}
    for name, record in manifest["files"].items():
        rel = PurePosixPath(name)
        if (rel.parent.as_posix() != "WayfarerCandidate/Content/Paks"
                or rel.suffix not in (".pak", ".ucas", ".utoc") or name != rel.as_posix()):
            raise ValueError("Unexpected program entry: " + name)
        src = safe(root / record["path"], root)
        if not src.is_relative_to(root / "Automation/Evidence") or digest(src) != record["sha256"]:
            raise ValueError("Bedside art package identity changed: " + str(src))
        files[name] = (src, record["sha256"])
    if not files:
        raise ValueError("No bedside wall packages selected.")
    return files
