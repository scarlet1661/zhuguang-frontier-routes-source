"""Reuse the existing Shipping observations for the K-01 galley release."""
import hashlib
import json
from pathlib import Path

try:
    from .builds import digest, load
except ImportError:
    from builds import digest, load


EVIDENCE = Path("Automation/Evidence")
UPPER = "K01BeddingStudy/galley-upper-locker-a"
LOWER = "K01GalleySinkStudy/lower-cabinets/inset-a/narrow-reveal"
MOUNT_SHA = "cf2cf66f16128144b1ad8d3468a59fe33c72fe568e34dc3e3600a71c7a84e791"
LOWER_MOUNT_SHA = "ea7cbad87dcbf50a2b69bcbfe483dad3e92cdd9812d1c63990a639695a89aa22"
NATIVE_SHA = "65845ee652c0b3c025eabc6f56e9751b2e9424c5cdc12662949f75cdce24deab"
NATIVE_GROUPS = (
    "K01GalleyDrinkStudy/cradles-b/detail-r1",
    "K01GalleySinkStudy/fixed-a", "K01GalleySinkStudy/fixed-a/fit-r2",
    *("K01GalleySinkStudy/lower-cabinets/" + name for name in (
        "closed-detail", "flush-drainboard", "unified-worktop", "front-c-louvers",
        "front-c-louvers/lip-finish", "inset-a", "inset-a/narrow-reveal")),
    *("K01BeddingStudy/living-service-wall-b/" + name for name in (
        "r2-stock-face", "b3-long-sweep", "b4-continuous-liner/r1-clock-fit", "a1-flush-panels")),
    UPPER,
)


def _receipt(path, expected):
    if digest(path) != expected:
        raise ValueError(f"Reviewed evidence changed: {path}")
    return load(path)


def _shipping(folder, receipt_sha):
    frames = _receipt(folder / "captures.json", receipt_sha)
    phase = load(folder / "phase-110.json")
    metrics = phase["presentationMetrics"]
    if (not frames["testOnly"] or not phase["passed"] or not phase["actualPackagedClient"]
            or phase["personalSaveAccessed"] or not metrics["normalEntry"]
            or not metrics["normalSessionUnchanged"] or metrics["samples"] != frames["samples"]):
        raise ValueError(f"Invalid Shipping observation: {folder}")
    for name, sha in frames["images"].items():
        if digest(folder / name) != sha:
            raise ValueError(f"Changed original Shipping image: {folder / name}")
    return frames


def _upper(root, view, receipt_sha):
    candidate = root / EVIDENCE / UPPER
    folder = candidate / "shipping" / view / "after/720"
    frames = _shipping(folder, receipt_sha)
    inputs = load(folder / "upper-inputs.json")
    if (digest(candidate / "mounted/files.json") != MOUNT_SHA or inputs["overlay"] != MOUNT_SHA
            or inputs["observer"] != frames["clientSha256"]):
        raise ValueError(f"Upper-locker capture used a different mount or observer: {folder}")
    return folder, frames


def capture(root, height):
    if str(height) == "720":
        return _upper(root, "galley", "4e7c15111bf29ced5aefbebe1de27a6a9e1476ae5d21fcf48fc5be8dc0137a60")
    if str(height) != "1080":
        raise ValueError(f"No reviewed galley frames at {height}p")
    candidate = root / EVIDENCE / LOWER
    folder = candidate / "shipping/1080"
    frames = _shipping(folder, "bf9f601270fef13073459b1b4bec9cae04492905d195ec35d53c87016477e163")
    review = _receipt(candidate / "photo-review.json",
                      "e86481fe742dbfc4340c69635c6749a3a8fca031e042aaa80a07cdade3953e7b")["photos"]["1080"]
    if (frames["images"] != review["afterImages"] or frames["clientSha256"] != review["client"]
            or root / review["after"] != folder):
        raise ValueError(f"Different inset-door or worktop frames: {folder}")
    lower = _receipt(candidate / "review-bundle/files.json", LOWER_MOUNT_SHA)
    cumulative = _receipt(root / EVIDENCE / UPPER / "mounted/files.json", MOUNT_SHA)
    baseline = load(root / EVIDENCE / "K01Berth808/normal/installed.json")["hashes"]
    for name, sha in lower.items():
        if sha != cumulative.get(name, baseline.get("WayfarerCandidate/Content/Paks/" + name)):
            raise ValueError(f"Earlier 1080p photo payload missing from cumulative mount: {name}")
    return folder, frames


def detail(root):
    return _upper(root, "oblique", "e97d42a059f1c24fc6a01c073cd04901180ef2a011d4286f2dd2aa3b1812c0cf")


def native_sources(root):
    groups = {}
    for name in NATIVE_GROUPS:
        folder = root / EVIDENCE / name
        pins = {"native-ready.json": digest(folder / "native-ready.json")}
        for prefix in (("native", "removal") if name == UPPER else ("native",)):
            reopen = folder / f"{prefix}-reopen.json"
            if load(reopen) != load(folder / f"{prefix}-import.json"):
                raise ValueError(f"Imported asset differs after reopen: {reopen}")
            pins[reopen.name] = digest(reopen)
        if name == UPPER:
            pins["retired-galley-signs.json"] = digest(folder / "retired-galley-signs.json")
        for asset, sha in load(folder / "native-ready.json").items():
            if digest(folder / "native" / asset) != sha:
                raise ValueError(f"Changed reviewed native input: {name}/{asset}")
        groups[name] = pins
    fingerprint = hashlib.sha256(json.dumps(groups, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    if fingerprint != NATIVE_SHA:
        raise ValueError("Galley native evidence differs from the reviewed source groups")
    return {"fingerprint": fingerprint, "groups": groups}
