"""Isolated experiment: native-r31 cloned to native-r31n with three all-opaque modules built as Nanite.

    r31n_nanite_pilot.py manifest before|after     SHA-256 of every file of native-r31, by relative path
    r31n_nanite_pilot.py all                        clone, nanite, readback, reopen, cook, shipping
    r31n_nanite_pilot.py <step>

No Blender export and no mesh import: the saved R31 meshes get Nanite settings in the private host and
the five opaque parent materials get the Nanite usage. native-r31 is only read. The monitored worker,
private editor host, isolated acceptance photos and desktop check are r31_native.py's own functions,
pointed at native-r31n; that module's file is not changed.
"""
import argparse
import ctypes
import hashlib
import os
from pathlib import Path
import shutil
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import r31_native as r31

load, write, digest, check, detail = r31.load, r31.write, r31.digest, r31.check, r31.detail
BASE = r31.EVIDENCE / "native-r31"
OUT = r31.EVIDENCE / "native-r31n"
PILOT = ["K01 | removable headrest and load shell", "K01 line | foot controls",
         "Cabin | lining, side services and window header"]
PARENTS = ["M_Cabin_Coat", "M_Cabin_CoatB", "M_Cabin_CoatBON", "M_Cabin_CoatN", "M_Cabin_Fabric"]
CONTENT = "host/Content/K01HelmNative"
COOKED = "host/Saved/Cooked/Windows/K01Native/Content/K01HelmNative"
# r31_native's functions read these module globals when called.
r31.OUT, r31.PART = OUT, OUT / "detail"
r31.__file__ = str(Path(__file__).resolve())  # monitored() restarts this file with --worker


def manifest(root):
    rows = {}
    for path in sorted(p for p in root.rglob("*") if p.is_file()):
        rows[path.relative_to(root).as_posix()] = [path.stat().st_size, digest(path)]
    total = hashlib.sha256("".join(f"{k}\0{v[0]}\0{v[1]}\n" for k, v in rows.items()).encode()).hexdigest()
    return dict(root=str(root), files=len(rows), bytes=sum(v[0] for v in rows.values()), sha256=total, entries=rows)


def clone():
    check(not (OUT / "detail-baseline.json").exists(), "native-r31n already cloned")
    check(load(BASE / "isolated-shipping.json")["passed"], "R31 was not accepted")
    detail.clone(BASE, OUT)  # shutil copies, no shared inode with native-r31
    for name in ("prepared.json",):
        shutil.copy2(BASE / name, OUT / name)
    for folder in (CONTENT, COOKED, "textures"):
        for path in (OUT / folder).rglob("*"):
            if path.is_file():
                check(path.stat().st_nlink == 1, ("Clone shares an inode", path))
    check(digest(OUT / "K01-helm.glb") == load(BASE / "cooked.json")["glbSHA256"]
          and digest(OUT / "runtime.json") == load(OUT / "prepared.json")["runtimeSHA256"], "Clone identity")
    write(OUT / "cloned.json", dict(base=str(BASE), linkCountOne=True, glb=digest(OUT / "K01-helm.glb")))


def editor(task, script, mode=None):
    host = r31.private_host()
    if mode:
        host.env["K01_NANITE_MODE"] = mode
    host.run(task, [host.engine, host.project, "-run=pythonscript", f"-script={script}", "-NoShaderCompile", *host.flags])


def nanite():
    check(not (OUT / "nanite-applied.json").exists(), "Nanite settings were already applied")
    editor("r31n-nanite-apply", HERE / "r31n_ue_nanite.py", "apply")
    check(load(OUT / "nanite-applied.json")["passed"], "Nanite settings were not applied")


def readback():
    editor("r31n-nanite-readback", HERE / "r31n_ue_nanite.py", "readback")
    report = load(OUT / "nanite-readback.json")
    check(report["passed"] and report["mode"] == "readback"
          and all(m["usedWithNaniteBefore"] for m in report["materials"])
          and all(m["settingsBefore"] == m["settings"] for m in report["meshes"]), "Saved Nanite settings differ")


def reopen():
    check(not (OUT / "native-reopened.json").exists(), "Need a fresh reopening")
    editor("r31n-module-reopen", HERE / "native_reopen_round.py")
    check(load(OUT / "native-reopened.json")["passed"], "Saved static mesh readback did not pass")


def changed(folder):
    left, right = BASE / folder, OUT / folder
    old = {p.relative_to(left).as_posix() for p in left.rglob("*") if p.is_file()}
    new = {p.relative_to(right).as_posix() for p in right.rglob("*") if p.is_file()}
    updated = sorted(p for p in old & new if digest(left / p) != digest(right / p))
    return dict(missing=sorted(old - new), added=sorted(new - old), updated=updated,
                unchanged=len(old & new) - len(updated),
                bytes={p: [(left / p).stat().st_size, (right / p).stat().st_size] for p in updated})


def cook():
    check(load(OUT / "nanite-readback.json")["passed"] and load(OUT / "native-reopened.json")["passed"],
          "Need the separate process readbacks")
    host = r31.private_host()
    sys.argv = [str(host.tools / "build_native.py"), "--reuse-import", "--iterate"]
    host.main()
    modules = {m["name"]: m["asset"].split(".")[-1] for m in load(OUT / "runtime.json")["modules"]}
    expected = {"Meshes/" + modules[n] for n in PILOT} | {"Materials/" + n for n in PARENTS}
    source, cooked_files = changed(CONTENT), changed(COOKED)
    stem = lambda rows: {str(Path(p).with_suffix("").as_posix()) for p in rows}
    check(not source["missing"] and not source["added"] and stem(source["updated"]) == expected,
          ("Unscoped editor asset change", source))
    check(not cooked_files["missing"] and expected <= stem(cooked_files["updated"]),
          ("Pilot assets were not recooked", cooked_files))
    cooked = load(OUT / "cooked.json")
    base = load(BASE / "cooked.json")
    check(cooked["source"] == base["source"] and cooked["glbSHA256"] == base["glbSHA256"]
          and cooked["modules"] == base["modules"], "Cook identity")
    prepared = load(OUT / "prepared.json")
    prepared.update(passed=True, finishMaterials={}, preparedSHA256=digest(OUT / "prepared.json"),
                    cookedSHA256=digest(OUT / "cooked.json"), reopenedSHA256=digest(OUT / "native-reopened.json"),
                    nanitePilot=dict(modules=PILOT, parents=PARENTS, appliedSHA256=digest(OUT / "nanite-applied.json"),
                                     readbackSHA256=digest(OUT / "nanite-readback.json")),
                    originalAssets={CONTENT: source, COOKED: cooked_files},
                    patchBytes={k: [base["patch"][k]["bytes"], v["bytes"]] for k, v in cooked["patch"].items()})
    write(OUT / "reimport-verified.json", prepared)


def shipping():
    r31.shipping()
    receipt = load(OUT / "isolated-shipping.json")
    receipt.update(experiment="native-r31n Nanite pilot, not a release candidate", nanitePilotModules=PILOT,
                   pilotScriptSHA256=digest(Path(__file__).resolve()),
                   acceptanceCodeSHA256=digest(HERE / "r31_native.py"))
    write(OUT / "isolated-shipping.json", receipt)


STEPS = dict(clone=clone, nanite=nanite, readback=readback, reopen=reopen, cook=cook, shipping=shipping)
r31.STEPS = STEPS


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("step", choices=["manifest", "all", *STEPS])
    parser.add_argument("which", nargs="?", choices=["before", "after"])
    parser.add_argument("--worker", action="store_true", help=argparse.SUPPRESS)
    args = parser.parse_args()
    ctypes.windll.kernel32.SetErrorMode(0x8003)
    check(r31.guard.normal_token(r31.guard.kernel.GetCurrentProcess()) and not r31.STOP.exists(), "Stop or elevated token")
    if args.worker:
        STEPS[args.step]()
        return
    if args.step == "manifest":
        rows = manifest(BASE)
        write(OUT / f"r31-manifest-{args.which}.json", rows)
        print(args.which, rows["files"], rows["bytes"], rows["sha256"], flush=True)
        if args.which == "after":
            before = load(OUT / "r31-manifest-before.json")
            same = before["entries"] == rows["entries"]
            print("native-r31 unchanged:", same, flush=True)
            check(same, "native-r31 changed during the experiment")
        return
    check((OUT / "r31-manifest-before.json").is_file(), "Record the native-r31 manifest first")
    logs = OUT / "logs"
    logs.mkdir(parents=True, exist_ok=True)
    if not (OUT / "preflight.json").exists():
        write(OUT / "preflight.json", r31.preflight())  # read-only checks of R29b and the desktop five
    steps = list(STEPS) if args.step == "all" else [args.step]
    try:
        with r31.acceptance_session(), r31.reserve("cook", timeout=600):
            for step in steps:
                print(step, flush=True)
                r31.monitored(step, logs)
    except BaseException:
        if not r31.STOP.exists():
            r31.postflight()
        raise


if __name__ == "__main__":
    main()
