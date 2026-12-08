"""Quarantine our 26 verified source copies, reopen, then retire only these copies."""
from datetime import datetime
import os
from pathlib import Path
import shutil
from assemble import HERE, HOST, MINING, OUT, FLAGS, base, hidden, idle, read, write, sha


def main():
    state = read(OUT / "latest.json")
    assert state["passed"] and state["gameMapIntact"] and state["inputsIntact"]
    idle(HOST)
    run = Path(state["run"])
    work = HOST / "Input282" / state["group"]
    plan = read(run / "plan.json")
    assert work.resolve().parent == (HOST / "Input282").resolve() and work.parent.parent == HOST
    original_copies = set(read(OUT / "native-130345/new-imports.json")) | set(read(run / "new-imports.json"))
    inputs = {f"Content/{row['source'][6:]}.uasset" for rows in plan["pieces"].values() for row in rows}
    assert len(inputs) == 26 and inputs <= original_copies
    parked = work / "retired-inputs"
    parked.mkdir(exist_ok=True)
    active = []
    size = 0
    for name in sorted(inputs):
        path = (HOST / name).resolve()
        assert path.parent in {HOST / "Content/Mining277", HOST / "Content/Mining280", HOST / "Content/Mining274/Terrain"}
        backup = parked / path.name
        assert backup.resolve().parent == parked.resolve() and not backup.exists()
        assert sha(path) == plan["imports"][name] == sha(MINING / name)
        active.append((path, backup))
        size += path.stat().st_size
    success = False
    try:
        for path, backup in active:
            path.rename(backup)
        script = work / "standalone.py"
        shutil.copy2(HERE / script.name, script)
        result = work / "standalone.json"
        evidence = run / ("clean-reopen-" + datetime.now().strftime("%H%M%S"))
        evidence.mkdir()
        code = hidden([str(base.ENGINE / "Binaries/Win64/UnrealEditor-Cmd.exe"), str(HOST / "HostProject.uproject"),
                       "-run=pythonscript", "-script=" + str(script), *FLAGS, "-NoSourceControl"], HOST,
                      dict(os.environ, WAYFARER_COMMANDLET="1", WAYFARER_MINE_ASSEMBLY="MAIN282",
                           PYTHONDONTWRITEBYTECODE="1"), "standalone", evidence)
        if result.is_file():
            shutil.copy2(result, evidence / "result.json")
        assert code == 0 and read(result)["passed"], str(evidence)
        success = True
    finally:
        for path, backup in active:
            if not success and backup.exists():
                assert not path.exists()
                backup.rename(path)
    for path, backup in active:
        assert sha(backup) == sha(MINING / path.relative_to(HOST))
        backup.unlink()
    parked.rmdir()
    # The first failed attempt wrote one scratch mesh. The original and the
    # accepted replacement both exist; keep its diagnostic JSON and log.
    failed = HOST / "Content/World282/R130345/SM_W03_Near_SW.uasset"
    if failed.is_file():
        assert failed.resolve().parent == HOST / "Content/World282/R130345" and not read(OUT / "native-130345/status.json")["passed"]
        assert (HOST / "Content/World282" / state["group"] / failed.name).is_file()
        size += failed.stat().st_size
        failed.unlink()
    write(OUT / "cleanup.json", dict(sourceCopies=26, bytesRecovered=size, checkedWithoutInputs=True,
                                     standaloneEvidence=str(evidence), sourceDigests=plan["imports"]))
    print("Independent reopen passed. Scratch bytes recovered:", size, flush=True)


if __name__ == "__main__":
    main()
