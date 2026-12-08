"""Read MAIN604's frozen delivery and run the project guard around both editor passes."""
import json
import os
import sys
from pathlib import Path

lab = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(lab / "Tools/Surface577"))
from diagnose import read, write, sha, module

root = lab.parent / "Starship-Interior/artifacts/gameplay-art/ART-K01-04-cockpit-structure-v1"
package = root / "candidate-liner-p0"
host = lab / "Automation/Work/Release382Assets"
evidence = lab / "Automation/Evidence/Cabin608"
target = Path("Content/Wayfarer/Inspection608/Liner")
handoff = read(root / "handoff-main604.json")
assert sha(package / "SHA256SUMS.txt") == "e30c295c29f190b784592b5ac5a110bce41a6750c61e05539e8dfff898e98edd"
for directory, delivery in handoff["deliver"].items():
    parent = root / directory
    sums = parent / "SHA256SUMS.txt"
    assert sha(sums) == delivery["sha256sums"]
    entries = {}
    for line in sums.read_text("utf-8-sig").splitlines():
        digest, name = line.split(maxsplit=1)
        f = (parent / name).resolve()
        assert f.is_relative_to(parent.resolve()) and f not in entries
        entries[f] = digest
    assert set(entries) == {p.resolve() for p in parent.rglob("*") if p.is_file() and p != sums}
    assert all(sha(f) == digest for f, digest in entries.items())

mapping = read(package / "data/replacement-map.json")
contract = lab.parent / mapping["contract"]["path"]
assert sha(contract) == mapping["contract"]["sha256"]
protected = {}
for p in mapping["parts"]:
    for name, digest in ((p["source"]["fbx"], p["source"]["sha256"]),
                         (p["current"]["nativeFile"], p["current"]["nativeFileSha256"])):
        f = lab.parent / name
        assert sha(f) == digest
        protected[f] = digest
    assert not p["current"]["runtimeBinding"]["collisionEnabled"]
    for name in p["current"]["materials"]:
        rel = Path("Content") / (name.removeprefix("/Game/") + ".uasset")
        assert sha(lab / rel) == sha(host / rel)
        protected[lab / rel] = sha(lab / rel)

assert not (lab / target).exists()
guard = module("cabin608_guard", lab / "Tools/World279/native.py")
out = evidence / "native"
assert not (lab / "Automation/stop-shipping-acceptance").exists()
guard.idle(host)
sys.path.insert(0, str(lab / "Tools/Workflow"))
from resource_budget import reserve

def run_phase(phase):
    env = dict(os.environ, WF608_LAB=str(lab), WF608_OUT=str(out), WF608_PACKAGE=str(package),
               WF608_PHASE=phase, WAYFARER_COMMANDLET="1", PYTHONDONTWRITEBYTECODE="1")
    args = [str(guard.base.ENGINE / "Binaries/Win64/UnrealEditor-Cmd.exe"), str(host / "HostProject.uproject"),
            "-run=pythonscript", "-script=" + str(Path(__file__).with_name("native.py")), *guard.FLAGS]
    with reserve("texture", timeout=60):
        code = guard.hidden(args, host, env, phase, out)
    assert code == 0 and (out / (phase + ".json")).is_file(), (phase, code)

if __name__ == "__main__":
    assert sys.argv[1:] in ([], ["--reopen"])
    out.mkdir(parents=True, exist_ok=True)
    if not sys.argv[1:]:
        assert not (host / target).exists() and not (out / "create.json").exists()
        run_phase("create")
    assert set(read(out / "create.json")) == {p["id"] for p in mapping["parts"]}
    run_phase("reopen")
    assets = {p.relative_to(host).as_posix():sha(p) for p in (host / target).glob("*.uasset")}
    assert len(assets) == 4 and all(sha(p) == h for p,h in protected.items())
    write(out / "assets.json", dict(assets=assets, reopened=True, installed=False, gpuVerified=False))
