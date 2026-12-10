"""Check, rehearse or apply the rollback of the installed desktop program to the release before it.

  check     compare the installed files and the rollback copies with both receipts; changes nothing
  rehearse  perform the rollback on a private copy of the changed files and verify the result; the desktop is untouched
  apply     restore the previous release on the desktop (needs --confirm and the game closed)

Only program files listed in both receipts are read or written. Player saves are never touched.
"""
import argparse
import os
from pathlib import Path
import shutil
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
from builds import LAB, digest, load, write

EVIDENCE = LAB / "Automation/Evidence/IntegratedDeparture"


def plan(current, previous):
    new, old = load(current), load(previous)
    if not (new["installed"] and old["installed"] and new["target"] == old["target"]
            and set(new["hashes"]) == set(old["hashes"])):
        raise ValueError("Receipts are not two installed releases of the same program")
    live, store = Path(new["target"]), Path(new["rollback"])
    changed = sorted(k for k in new["hashes"] if new["hashes"][k] != old["hashes"][k])
    for key in changed:
        rel = Path(key)
        if rel.is_absolute() or {"..", "saved", "playerdata", "userdata", "verification"}.intersection(
                s.lower() for s in rel.parts):
            raise ValueError("Unexpected program path " + key)
    return new, old, live, store, changed


def state(new, old, live, store, changed):
    rows = {}
    for key in changed:
        actual = digest(live / key)
        rows[key] = dict(installed="current" if actual == new["hashes"][key] else
                         "previous" if actual == old["hashes"][key] else "unknown",
                         rollbackCopyIsPrevious=digest(store / key) == old["hashes"][key])
    return rows


def restore(root, store, old, changed, tag):
    done = []
    for key in changed:
        dst = root / key
        temp = dst.with_name(dst.name + "." + tag)
        if temp.exists():
            raise ValueError("Leftover temporary file " + str(temp))
        shutil.copyfile(store / key, temp)
        if digest(temp) != old["hashes"][key]:
            temp.unlink()
            raise ValueError("Rollback copy differs from the previous release: " + key)
        os.replace(temp, dst)
        done.append(key)
    return done


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("action", choices=("check", "rehearse", "apply"))
    parser.add_argument("--current", type=Path, default=EVIDENCE / "normal-r34/installed.json")
    parser.add_argument("--previous", type=Path, default=EVIDENCE / "normal-r22/installed.json")
    parser.add_argument("--confirm", action="store_true")
    args = parser.parse_args()
    new, old, live, store, changed = plan(args.current, args.previous)
    rows = state(new, old, live, store, changed)
    if args.action == "check":
        print(dict(changedFiles=len(changed), files=rows))
        return
    if not all(r["rollbackCopyIsPrevious"] for r in rows.values()):
        raise ValueError("A rollback copy is missing or differs from the previous release")
    if args.action == "rehearse":
        with tempfile.TemporaryDirectory(prefix="rollback-rehearsal-", dir=args.current.parent) as folder:
            root = Path(folder)
            for key in changed:
                (root / key).parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(live / key, root / key)
            before = {k: digest(root / k) for k in changed}
            restore(root, store, old, changed, "rehearsal")
            after = {k: digest(root / k) for k in changed}
            passed = (before == {k: new["hashes"][k] for k in changed}
                      and after == {k: old["hashes"][k] for k in changed})
        untouched = all(digest(live / k) == new["hashes"][k] for k in changed)
        record = dict(passed=passed and untouched, rehearsedOn="private copy of the changed files", files=changed,
                      desktopUntouched=untouched, from_=new.get("task"), to=old.get("task"), personalSaveAccessed=False)
        write(args.current.parent / "rollback-rehearsal.json", record)
        print(record)
        if not record["passed"]:
            raise SystemExit(1)
        return
    if not args.confirm:
        raise SystemExit("apply needs --confirm: it replaces the installed desktop program files " + ", ".join(changed))
    if any(r["installed"] != "current" for r in rows.values()):
        raise ValueError(("The desktop is not the current release", rows))
    import importlib
    sys.path.insert(0, str(LAB / "Tools"))
    guard = importlib.import_module("Verify-ShippingRuntime")
    guard.processes()
    busy = [m for m in guard._last_process_metadata.values() if str(live).lower() in str(m).lower()]
    if busy:
        raise ValueError("The desktop program is running")
    done = restore(live, store, old, changed, "rollback")
    final = state(new, old, live, store, changed)
    if not all(r["installed"] == "previous" for r in final.values()):
        raise ValueError(("Rollback incomplete", final))
    write(args.current.parent / "rolled-back.json", dict(passed=True, restored=done, to=old.get("task"),
                                                        personalSaveAccessed=False))
    print("Desktop restored to", old.get("task"), "- run Tools/Workflow/versions.py to refresh the version page")


if __name__ == "__main__":
    main()
