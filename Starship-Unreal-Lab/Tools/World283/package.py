"""Build a private full-game test with terrain substitutions confined to the fixed audit phase."""
import ctypes
import datetime
import os
from pathlib import Path
import shutil
import sys

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "World279"))
import native
from shipping import base, flight, LAB, E, HOST, SOURCE, guard, read, write, sha

OUT = E / "MiningGame283-20261101"
PREP = LAB.parent / "Starship-Interior/artifacts/gameplay-art/ART-WORLD-03-mining-surroundings-v1/prep-p1-integration"
ART_SHA = "a1b54e822d8ffa27949577599fc3b48b988688998ac994655a536cdedb736d87"


def site_table():
    assert sha(PREP / "SHA256SUMS") == ART_SHA
    assembly = read(PREP / "data/assembly-index.json")
    materials = read(PREP / "data/material-slots.json")
    metadata = read(PREP / "data/lod-metadata.json")
    check = read(E / "MiningAssembly282-20261101/native-130452/reopen.json")
    actual = {piece["unit"]: piece for piece in check["pieces"]}
    rows = []
    for piece in assembly["terrain"]:
        name = piece["staticMesh"]
        for lod, sections in enumerate(actual[name]["lods"]):
            assert all(s["slot"] in materials["materials"] for s in sections)
            assert {s["slot"]: s["triangles"] for s in sections} == piece["lods"][lod]["trianglesPerSlot"]
        lo, hi = metadata["chunks"][name]["boxUnionUEcm"]
        vec = lambda xyz: "FVector(" + ",".join(map(str, xyz)) + ")"
        rows.append(f'{{TEXT("{name}"),true,FBox({vec(lo)},{vec(hi)})}}')
    assert len(rows) == 8
    for name in ("SM_W03_GroundPaint", "SM_W03_NearRefs"):
        assert name in actual
        rows.append(f'{{TEXT("{name}"),false,FBox(ForceInit)}}')
    sun = next(v for v in read(LAB / "Docs/ArtContracts/ART-WORLD-01-P0-main257-review.json")["portLighting"] if v["locationId"] == "mine_surface")
    rot = sun["lightRotatorDegrees"]
    return ("struct FMineSpec283 { const TCHAR* Name; bool Terrain; FBox Box; };\n"
            "static const FMineSpec283 MinePieces283[]={\n" + ",\n".join(rows) + "\n};\n"
            f'static const FRotator MineLight283({rot["pitch"]},{rot["yaw"]},0);\n')


def build(out=OUT, task="MAIN283", label="Mine283", audit_include=None, extra_assets=None):
    native.idle(HOST)
    old = read(E / "World279-20261101/plan.json")
    assert HOST == Path(old["host"]) and flight.hashes(HOST) == old["hostCode"] and old["revision"] == 2
    assert guard.normal_token(guard.kernel.GetCurrentProcess()) and not ctypes.windll.shell32.IsUserAnAdmin()
    ctypes.windll.kernel32.SetErrorMode(0x8003)
    cfg = HOST / "Config/DefaultGame.ini"
    assert sha(cfg) == old["config"] and sha(PREP / "SHA256SUMS") == ART_SHA
    verified = read(E / "MiningAssembly282-20261101/cleanup.json")
    roots = {p:d for p,d in verified["sourceDigests"].items() if p.startswith(("Content/Mining274/Materials/","Content/Mining274/Textures/"))}
    assert len(roots) == 10
    mesh_dir = native.HOST / "Content/World282/R130452"
    meshes = [p for p in mesh_dir.glob("*.uasset")]
    assert {p.stem for p in meshes} == {r["unit"] for r in read(E / "MiningAssembly282-20261101/native-130452/reopen.json")["pieces"]}
    roots.update({p.relative_to(native.HOST).as_posix(): sha(p) for p in meshes})
    roots.update(extra_assets or {})
    for rel,digest in roots.items():
        if (HOST / rel).exists(): assert sha(HOST / rel) == digest
        else: base.checked_copy(native.HOST/rel, HOST/rel, digest)
    private = HOST / SOURCE / "WayfarerRuntime/Private"
    audit = private / "WayfarerPackageAudit.cpp"
    old_cfg, old_audit = cfg.read_bytes(), audit.read_bytes()
    text = old_audit.decode("utf-8-sig")
    once = base.replace_once
    text = once(text, '#include "WayfarerPackageAudit.h"', '#include "WayfarerPackageAudit.h"\n#include "SceneViewExtension.h"\n#include "Camera/CameraActor.h"\n#include "StaticMeshResources.h"\n#include "Components/DirectionalLightComponent.h"')
    text = once(text, '#include "FlightRuntime.inl"', '#include "FlightRuntime.inl"\n#include "MineRuntime.inl"')
    text = once(text, '&&Phase!=36)', '&&Phase!=36&&Phase!=37)')
    text = once(text, '||Phase==35){', '||Phase==35||Phase==37){')
    text = once(text, '    if(Phase==35||Phase==36)', '    if(Phase==37){if(auto Result=MineGame283(R)){PresentationMetrics=Result;Finish(R);}return;}\n    if(Phase==35||Phase==36)')
    include, table = private/"MineRuntime.inl", private/"MineSite283.inl"
    assert not include.exists() and not table.exists()
    stamp = datetime.datetime.now().strftime("%H%M%S")
    work = out/("build-"+stamp)
    work.mkdir(parents=True)
    archive = LAB/"Builds"/(label+"-test-"+stamp)
    assert not archive.exists()
    (work/"audit-before.cpp").write_bytes(old_audit)
    (work/"config-before.ini").write_bytes(old_cfg)
    # UAT puts its binary and cook in the isolated host. Restore its previous source and config after archiving.
    try:
        if audit_include is None:
            shutil.copy2(HERE/"MineRuntime.inl",include)
        else:
            include.write_text(audit_include, "utf8")
        shutil.copy2(include, work/include.name)
        table.write_text(site_table(),"utf8")
        shutil.copy2(table,work/table.name)
        audit.write_text(text,"utf8")
        folders = {"/Game/World282/R130452"} | {"/Game/"+Path(p).parent.relative_to("Content").as_posix() for p in (extra_assets or {})}
        cook_settings = ''.join(f'+DirectoriesToAlwaysCook=(Path="{f}")\n' for f in sorted(folders))
        cfg.write_bytes(old_cfg + b'\n[/Script/UnrealEd.ProjectPackagingSettings]\n' + cook_settings.encode("utf8"))
        base.OUT=work
        base.paths=lambda:(HOST,archive)
        write(work/"plan.json",dict(task=task,qaOnly=True,archive=str(archive),assets=roots,prepSHA=ART_SHA))
        base.build()
        assert read(work/"static.json")["passed"]
        write(out/"candidate.json",dict(task=task,build=str(work),archive=str(archive),testOnly=True))
    finally:
        cfg.write_bytes(old_cfg)
        audit.write_bytes(old_audit)
        for path in (include,table):
            if path.exists():path.unlink()
        assert flight.hashes(HOST)==old["hostCode"] and sha(cfg)==old["config"]


if __name__ == "__main__":
    build()
