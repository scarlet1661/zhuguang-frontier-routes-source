"""Replay the MAIN350 one-unit sale in its cooked cockpit with isolated audit inputs."""
import argparse
import ctypes
import sys
from pathlib import Path

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parent / "Patrol334"))
import flight_audit as audit

evidence = audit.LAB / "Automation/Evidence"
normal = evidence / "Partial350/normal"
audit.STATIC = normal / "static.json"
source = audit.LAB / "Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private"

def run(action, meadow=False):
    audit.OUT = evidence / ("Meadow353" if meadow else "Relay352") / "shipping"
    static = audit.read(audit.STATIC)
    if action == "build":
        script = here / ("MeadowAudit.inl" if meadow else "RelayAudit.inl")
        audit.build(prepare=lambda: audit.OUT.mkdir(parents=True, exist_ok=True),
                    audit=source / "WayfarerPatch323Audit.inl",
                    edit_names={"WayfarerParts349Audit.inl"},
                    edit_source=lambda name, data: script.read_bytes(),
                    marker="meadow353 resume sale" if meadow else "relay352 resume real partial sale")
        return
    build = audit.read(audit.OUT / "build.json")
    assert build["productionSources"] == static["sourceHashes"] and build["testOnly"] and build["hostRestored"]
    receipt = audit.read(normal / "partial1080.json")
    assert receipt["passed"] and receipt["sha256"] == static["hashes"][audit.EXE.as_posix()]
    seed = Path(receipt["fixture"]) / "campaign-unreal.json"
    assert seed.resolve().is_relative_to(Path(static["root"]) / "WayfarerCandidate/Automation/Verification")
    assert audit.sha(seed) == "7c15257a2501795bc2935b45e8eb769bcd067dccea78a336d2bb320f50e739ae"
    if meadow:
        audit.render(int(action), seed=seed.read_bytes(), expected_samples=4, processing_sale=True, sale_checkpoint="save")
        ended = (audit.OUT / action / "post-sale-test-fixture.json").read_bytes()
        audit.render(int(action), seed=ended, expected_samples=0, processing_sale=True, sale_checkpoint="reload")
    else:
        audit.render(int(action), seed=seed.read_bytes(), expected_samples=3, processing_sale=True)

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["build", "720", "1080"])
    parser.add_argument("--meadow", action="store_true", help="Cancel at relay, carry the same parts to meadow, then reopen.")
    ctypes.windll.kernel32.SetErrorMode(0x8003)
    args = parser.parse_args()
    run(args.action,args.meadow)
