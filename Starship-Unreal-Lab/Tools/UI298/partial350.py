"""Build and accept the partial-sale journey on the signed MAIN348 processing order."""
import ctypes
import sys
from pathlib import Path
import release

release.OUT = release.E / "Partial350/normal"
release.DEST = release.LAB / "Builds/Wayfarer-Playable-350"
modes = ("partial720", "partial1080", "flow", "1080")


def install():
    out = release.OUT
    plan = release.read(out / "plan.json")
    assert plan["version"] == 350 and plan["hostRestored"] and not plan["testOnly"]
    digest = plan["normalExecutableSHA"]
    review = release.read(out / "visual-review.json")
    assert review["passed"] and review["normalExecutableSHA"] == digest
    for mode in modes:
        name = "flight1080" if mode == "1080" else mode
        run = release.read(out / (name + ".json"))
        assert run["passed"] and run["pid"] is None and run["sha256"] == digest
        assert not any(run[k] for k in ("personalSaveAccessed", "nativeWindows", "osInput"))
        if mode.startswith("partial"):
            folder = Path(run["output"])
            assert run["phases"] == [91, 92]
            assert set(review[mode]) == {"parts-" + name + ".png" for name in ("sell", "sold", "remainder", "ledger")}
            assert all(release.sha(folder / f) == h for f, h in review[mode].items())
    assert release.read(out.parent / "stability/verified.json")["candidateAccepted"]
    assert release.read(out / "static.json")["sourceHashes"] == release.playable.candidate.hashes(release.LAB)
    client = release.playable
    client.OUT, client.DEST, client.paths = out, release.DEST, release.paths
    client.OLD = release.E / "Parts349-r2/normal/installed.json"
    client.install(349, 350)


if __name__ == "__main__":
    ctypes.windll.kernel32.SetErrorMode(0x8003)
    mode, = sys.argv[1:]
    if mode == "build":
        release.build(350)
    elif mode in modes:
        release.smoke(mode)
    elif mode == "stability":
        from parts349_native import run
        run(release.OUT.parent, partial=True)
    elif mode == "install":
        install()
    else:
        raise ValueError(mode)
