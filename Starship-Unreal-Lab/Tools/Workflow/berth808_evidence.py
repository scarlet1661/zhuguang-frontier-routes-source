"""Authenticate the previously photographed B wall and its final pillow-side junction."""
import hashlib
import json
from pathlib import Path

try:
    from .builds import digest, load
except ImportError:
    from builds import digest, load


STUDY = Path("Automation/Evidence/K01BeddingStudy")
FINAL = STUDY / "berth-reading-zone-b-pillow-joint"
MOUNT_SHA = "95b61e90c6dd19c05c8686b8780e680c1b5e64b033e63fa85f33471046648628"
CAPTURE_SHA = {
    "720": "70b45465fb52cd02818d2981f3ae8c12efe44e22612360147d85250dab774ba3",
    "1080": "0e4481e642cf298d91fc9ab3eb6706350bffd6b39e833819a1821d5efcd58c9b",
    "near/1080": "bfeea7c2c0b7aa0d34bca4fbee2017106101f0c0e17cdf3cd3d1340c6b0952f8",
}
# This fingerprint covers the recorded native asset identities and reopen
# receipts together, independently of Windows text-file newline handling.
NATIVE_SHA = "cce17fe404bb6bd7b9e2d8c666b219d70225643488dcdede3ea4cff565d1dfb5"
NATIVE_GROUPS = (
    "bedside-wall-b", "bedside-wall-b-weave-r2", "berth-postcard-c",
    "berth-reading-lamp-c/reference-fit", "berth-reading-lamp-c/reference-fit/opal-calibrated",
    "shelf-and-ceiling-a/projection-focus", "berth-header-plain-a", "berth-header-fabric-continuous",
    "berth-reading-zone-b/initial", "berth-reading-zone-b/left/opal", "berth-reading-zone-b",
    "berth-reading-zone-b-joints", "berth-reading-zone-b-pillow-joint",
)


def _capture(root, view, input_name, mount_key):
    candidate = root / FINAL
    folder = candidate / "shipping" / view
    receipt = folder / "captures.json"
    if digest(receipt) != CAPTURE_SHA[view]:
        raise ValueError(f"Different isolated Shipping capture: {receipt}")
    frames = load(receipt)
    inputs = load(folder / input_name)
    if (MOUNT_SHA != digest(candidate / "mounted/files.json") or inputs[mount_key] != MOUNT_SHA
            or frames["clientSha256"] != inputs["client"] or frames["testOnly"] is not True):
        raise ValueError(f"Unexpected captured wall mount or observer: {folder}")
    run = load(folder / "phase-110.json")
    metrics = run["presentationMetrics"]
    if (not run["passed"] or not run["actualPackagedClient"] or run["personalSaveAccessed"]
            or not metrics["normalEntry"] or metrics["samples"] != frames["samples"]):
        raise ValueError(f"Invalid isolated Shipping observation: {folder}")
    for name, sha in frames["images"].items():
        if digest(folder / name) != sha:
            raise ValueError(f"Changed original Shipping image: {folder / name}")
    return folder, frames


def capture(root, height):
    return _capture(root, str(height), "header-inputs.json", "mount")


def closeup(root):
    return _capture(root, "near/1080", "inputs.json", "overlay")


def native_sources(root):
    folders = {}
    for name in NATIVE_GROUPS:
        folder = root / STUDY / name
        ready = folder / "native-ready.json"
        pins = {"native-ready.json": digest(ready)}
        for reopen in sorted(folder.glob("*reopen*.json")):
            if "safety" in reopen.name:
                continue
            if load(reopen) != load(reopen.with_name(reopen.name.replace("reopen", "import"))):
                raise ValueError(f"Imported asset differs after reopen: {reopen}")
            pins[reopen.name] = digest(reopen)
        folders[name] = pins
    fingerprint = hashlib.sha256(json.dumps(folders, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    if fingerprint != NATIVE_SHA:
        raise ValueError("Native wall evidence differs from the reviewed revision")
    for name in NATIVE_GROUPS:
        folder = root / STUDY / name
        for asset, sha in load(folder / "native-ready.json").items():
            if digest(folder / "native" / asset) != sha:
                raise ValueError(f"Changed reviewed native input: {name}/{asset}")
    return {"fingerprint": fingerprint, "groups": folders}
