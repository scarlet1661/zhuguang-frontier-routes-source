"""Build the MAIN723 client with whole-rock recognition and its matching mine observer."""
import hashlib
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "UI298"))
import release
from beacon_distance671 import build
from candidate_review import game, observe_stop_request
from Workflow.resource_budget import reserve


def main():
    observe_stop_request()
    lab = game.lab
    evidence = lab / "Automation/Evidence"
    normal = evidence / "RobotDispatch723/normal-r1"
    desktop = game.read(normal.parent / "desktop-installation.json")
    baseline = game.read(normal / "static.json")
    assert game.digest(Path(desktop["executable"])) == desktop["executableSha256"]
    assert desktop["executableSha256"] in baseline["hashes"].values()
    pins = {key: lab / path for key, path in
            game.read(normal / "acceptance-plan.json")["options"]["baseline_sources"].items()}
    root = lab / "Plugins/WayfarerRuntime/Source"
    expected = baseline["sourceHashes"].copy()
    for name, digest in expected.items():
        assert game.digest(pins.get(name, root / name)) == digest, name
    for name in ("WayfarerOuterArt.cpp", "WayfarerCavern613Audit.inl"):
        key = "WayfarerRuntime/Private/" + name
        pins[key] = root / key
        expected[key] = game.digest(pins[key])
    signature = hashlib.sha256(repr(sorted(expected.items())).encode()).hexdigest()
    out = evidence / "DriftCut719/whole-motherrock/shipping-723" / signature[:16]
    if not (out / "build.json").exists():
        with reserve("build"):
            build(out, 723, isolated_sources=pins)
    record = game.read(out / "build.json")
    assert record["sourceHashes"] == expected and record["baseContent"] == 723
    assert record["ordinarySources"] and record["hostRestored"]
    assert game.digest(out / record["binary"]) == record["sha256"]
    print(out / record["binary"])


if __name__ == "__main__":
    main()
