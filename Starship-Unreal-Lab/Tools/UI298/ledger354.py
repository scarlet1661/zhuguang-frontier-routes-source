"""Run the two industrial-ledger endings and the next shipment on the desktop candidate."""
import ctypes
import sys
from pathlib import Path

import release

release.OUT = release.E / "Ledger354/normal"
release.DEST = release.LAB / "Builds/Wayfarer-Playable-354"
ledger_modes = ("relayledger720", "relayledger1080", "meadowledger720", "meadowledger1080")


def install():
    out = release.OUT
    plan = release.read(out / "plan.json")
    review = release.read(out / "visual-review.json")
    assert plan["version"] == 354 and plan["hostRestored"] and not plan["testOnly"]
    assert review["passed"] and review["normalExecutableSHA"] == plan["normalExecutableSHA"]
    for mode in (*ledger_modes, "flow", "flight1080"):
        result = release.read(out / (mode + ".json"))
        assert result["passed"] and result["sha256"] == plan["normalExecutableSHA"]
        assert result["pid"] is None and not any(result[k] for k in ("nativeWindows", "personalSaveAccessed", "osInput"))
        if mode in ledger_modes:
            meadow = mode.startswith("meadow")
            assert result["phases"] == ([94, 95] if meadow else [93])
            expected = ["lg-m" + suffix for suffix in ("", "-hist", "-order", "-loading", "-ready", "-depart")] if meadow else ["lg-r", "lg-r-hist"]
            images = review[mode]
            assert set(images) == {name + ".png" for name in expected}
            assert all(release.sha(Path(result["output"]) / name) == h for name, h in images.items())
    assert release.read(out / "static.json")["sourceHashes"] == release.playable.candidate.hashes(release.LAB)
    client = release.playable
    client.OUT, client.DEST, client.paths = out, release.DEST, release.paths
    client.OLD = release.E / "Partial350/normal/installed.json"
    client.install(350, 354)


if __name__ == "__main__":
    ctypes.windll.kernel32.SetErrorMode(0x8003)
    mode, = sys.argv[1:]
    if mode == "build":
        release.build(354)
    elif mode in (*ledger_modes, "flow", "1080"):
        release.smoke(mode)
    elif mode == "install":
        install()
    else:
        raise ValueError(mode)
