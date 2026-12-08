"""Release only the cooked K-01 layers photographed on top of ordinary MAIN809."""
from pathlib import PurePosixPath
try:
    from .builds import digest,load,safe
except ImportError:
    from builds import digest,load,safe

SELECTION = "Automation/Evidence/K01GalleyDining820/selection.json"
SELECTION_SHA = "4b3f827643920aaa18a59a31923a4512947e6608c4209f2d2f6a1b34e9c1e9ba"
MOUNT_SHA = "b3174db4a1d67c3fb726bd96627fe3c3f88834d32efc90c3a1a3dee734d8cf76"


def release_files(root):
    selection = safe(root/SELECTION,root)
    if digest(selection) != SELECTION_SHA:
        raise ValueError("MAIN820 galley/dining selection changed")
    record = load(selection)
    mounted = safe(root/record["photographedMount"],root)
    if (digest(mounted) != record["mountSHA256"] or record["mountSHA256"] != MOUNT_SHA or
            record["baselineVersion"] != 809 or
            digest(root/"Automation/Evidence/K01Galley809/normal/installed.json") != record["baselineInstalledSHA256"]):
        raise ValueError("MAIN820 reviewed mount or MAIN809 baseline changed")
    manifests = [mounted]
    for ref in record["doorFinishMounts"].values():
        path = safe(root/ref["path"],root)
        if digest(path) != ref["sha256"]:
            raise ValueError("MAIN820 reviewed C03 door finish changed")
        manifests.append(path)
    contents = {}
    for path in manifests:
        for name,sha in load(path).items():
            if name in contents:
                raise ValueError("Duplicate MAIN820 package file: "+name)
            contents[name] = path.parent/name,sha
    out = {}
    for name,row in record["files"].items():
        relative = PurePosixPath(name)
        source = safe(root/row["path"],root)
        if (relative.parent.as_posix() != "WayfarerCandidate/Content/Paks" or name != relative.as_posix() or
                relative.suffix not in (".pak",".utoc",".ucas") or
                contents.get(relative.name) != (source,row["sha256"]) or digest(source) != row["sha256"]):
            raise ValueError("Unexpected MAIN820 desktop package input: "+name)
        out[name] = source,row["sha256"]
    if len(out) != 42 or len(contents) != len(out):
        raise ValueError("Incomplete MAIN820 cooked package set")
    return out
