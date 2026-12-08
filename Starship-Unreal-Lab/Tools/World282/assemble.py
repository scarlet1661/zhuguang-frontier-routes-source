"""Build the frozen mine candidate's three-LOD assets inside the QA game host only."""
import ctypes
import datetime
import json
import os
from pathlib import Path
import shutil
import sys

import numpy as np

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
LAB = HERE.parents[1]
EVIDENCE = LAB / "Automation/Evidence"
OUT = EVIDENCE / "MiningAssembly282-20261101"
sys.path.insert(0, str(HERE.parent / "World279"))
from native import FLAGS, HOST, base, guard, hidden, idle, read, sha, write

MINING = Path(os.environ["TEMP"]) / "WayfarerRuntimeBuild/20261031-213640-1d70c730"
ART = LAB.parent / "Starship-Interior/artifacts/gameplay-art/ART-WORLD-03-mining-surroundings-v1"
ORIGINAL_MATS = "Wayfarer/Runtime/SurfacePorts162/AGP005B/Materials/"
SAMPLE = {"MI_W01_MoonRegolith", "MI_W01_MinePitRock", "MI_W03_DumpRock"}


def asset_manifest(folder):
    state = read(EVIDENCE / folder / "native-run.json")
    assert state["passed"] and not state["pid"] and Path(state["host"]) == MINING
    return {Path(p).as_posix(): h for p, h in read(Path(state["evidence"]) / "assets.json").items()}


def prepare():
    accepted = read(EVIDENCE / "MiningPackage281-20261101/review.json")
    assert accepted["formalLodPackageHeld"] and not accepted["blockingAuthorRepairs"]
    assert sha(ART / "candidate-p1-terrain-r2/SHA256SUMS") == accepted["inventory"]["sha256sums"]
    manifests = {}
    for folder in ("MiningMaterials274-20261031", "MiningTrial277-20261031", "MiningTrial280-20261101"):
        manifests.update(asset_manifest(folder))
    trial = Path(read(EVIDENCE / "MiningTrial280-20261101/run.json")["evidence"]) / "trial"
    pieces = {}
    materials = {}
    sources = {}

    def source_asset(path):
        relative = "Content/" + path.removeprefix("/Game/") + ".uasset"
        assert sha(MINING / relative) == manifests[relative], relative
        sources[relative] = manifests[relative]
        return path

    for lod in range(3):
        directory = trial / f"lod{lod}"
        for spec in read(directory / "data/build.json")["units"]:
            name = spec["unit"]
            with np.load(directory / spec["npz"], allow_pickle=False) as arrays:
                counts = np.bincount(arrays["S"], minlength=len(spec["slots"]))
            counts = {slot: int(n) for slot, n in zip(spec["slots"], counts, strict=True) if n}
            assert sum(counts.values()) == spec["triangles"]
            folder = "Mining280" if name == "SM_W03_Near_NE" else "Mining277"
            path = source_asset(f"/Game/{folder}/{name}_LOD{lod}")
            pieces.setdefault(name, []).append(dict(source=path, counts=counts))
    assert len(pieces) == 8
    for piece in read(ART / "staging-p0/manifest.json")["pieces"]:
        name = piece["unit"]
        if name in ("SM_W03_GroundPaint", "SM_W03_NearRefs"):
            path = source_asset("/Game/Mining274/Terrain/" + name)
            pieces[name] = [dict(source=path, counts=piece["triangleSlots"])]
    assert len(pieces) == 10
    for lods in pieces.values():
        for row in lods:
            for name in row["counts"]:
                if name in SAMPLE:
                    materials[name] = source_asset("/Game/Mining274/Materials/" + name)
                else:
                    assert name.startswith("MI_AGP005B_")
                    path = ORIGINAL_MATS + name
                    assert sha(HOST / ("Content/" + path + ".uasset")) == sha(LAB / ("Content/" + path + ".uasset"))
                    materials[name] = "/Game/" + path
    source_asset("/Game/Mining274/Materials/M_W03_Surface")
    for surface in ("Regolith", "Rock"):
        for channel in ("BC", "N", "ORM"):
            source_asset(f"/Game/Mining274/Textures/T_W03_{surface}_{channel}")
    assert len(sources) == 36 and not any("MI_W03_HaulRoad" in p for p in sources)
    return dict(pieces=pieces, materials=materials, imports=sources)


def main():
    assert len(sys.argv) == 1 and guard.normal_token(guard.kernel.GetCurrentProcess())
    ctypes.windll.kernel32.SetErrorMode(0x8003)
    OUT.mkdir(parents=True, exist_ok=True)
    idle(HOST)
    assert HOST != MINING and (HOST / "Content/Wayfarer/Maps/WayfarerPlay.umap").is_file()
    plan = prepare()
    stamp = datetime.datetime.now().strftime("%H%M%S")
    run = OUT / ("native-" + stamp)
    run.mkdir()
    group = "R" + stamp
    work = HOST / "Input282" / group
    work.mkdir(parents=True, exist_ok=False)
    plan["group"] = group
    plan["host"] = str(HOST)
    write(work / "plan.json", plan)
    write(run / "plan.json", plan)
    copies = []
    for relative, digest in plan["imports"].items():
        dest = HOST / relative
        if not dest.exists():
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(MINING / relative, dest)
            copies.append(relative)
        assert sha(dest) == digest, relative
    write(run / "new-imports.json", copies)
    script = work / "scene.py"
    shutil.copy2(HERE / "scene.py", script)
    command = [str(base.ENGINE / "Binaries/Win64/UnrealEditor-Cmd.exe"), str(HOST / "HostProject.uproject"),
               "-run=pythonscript", "-script=" + str(script), *FLAGS, "-NoSourceControl"]
    game_map = HOST / "Content/Wayfarer/Maps/WayfarerPlay.umap"
    before = sha(game_map)
    state = dict(task="MAIN282", run=str(run), group=group, gpu=False, installed=False, passed=False)
    try:
        for phase in ("assemble", "reopen"):
            env = dict(os.environ, WAYFARER_COMMANDLET="1", WAYFARER_MINE_ASSEMBLY="MAIN282",
                       WAYFARER_MINE_PHASE=phase, PYTHONDONTWRITEBYTECODE="1")
            code = hidden(command, HOST, env, phase, run)
            result = work / (phase + ".json")
            if result.is_file():
                shutil.copy2(result, run / result.name)
            assert code == 0 and result.is_file() and read(result)["passed"], str(result)
        state["passed"] = True
    finally:
        state["gameMapIntact"] = before == sha(game_map)
        state["inputsIntact"] = all(sha(HOST / n) == sha(MINING / n) == h for n, h in plan["imports"].items())
        write(run / "status.json", state)
        write(OUT / "latest.json", state)
    assert state["gameMapIntact"] and state["inputsIntact"]
    print(json.dumps(state), flush=True)


if __name__ == "__main__":
    main()
