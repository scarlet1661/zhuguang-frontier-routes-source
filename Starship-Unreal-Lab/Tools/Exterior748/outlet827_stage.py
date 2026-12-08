"""Stage only the two Kestrel stern outlet rings on the installed MAIN826 content."""
import csv
import os
from pathlib import Path
import shutil
import struct
import sys

LAB = Path(__file__).resolve().parents[2]
sys.path.insert(0,str(LAB/"Tools/K01Bedding"))
from duty_tablet_stage import pinned, snapshot
from galley_open_client import prepare_playable
from galley_upper_client import use_host_shell
from service_wall_b3_client import background_scope
from service_wall_client import exterior, game

EV = LAB/"Automation/Evidence"
OUT = EV/"K01HullOutlet827"
BASE = EV/"K01Breakfast826/normal"
NAMES = {f"part_{i:05d}":f"/Game/Wayfarer/Meshes/batch_013_part_{i:05d}" for i in (2475,2476)}
MATERIAL = "/Game/Wayfarer/Materials/Instances/MI_mat_0240"
CONTAINER = "z"*70+"K01HullOutlet_827_P"
COMMAND = Path(__file__).with_name("native.py")


def chunk_table(raw):
    assert raw[:16] == b"-==--==--==--==-"
    offset,count = struct.unpack_from("<II",raw,20)
    assert offset+12*count <= len(raw)
    return {raw[i:i+12] for i in range(offset,offset+12*count,12)}


def installed_owners():
    release = game.read(BASE/"static.json")
    install = game.read(BASE/"installed.json")
    assert release["version"] == install["version"] == 826 and install["hashes"] == release["hashes"]
    # UE's ExportBundleData and BulkData use the stable package ID. Read both
    # from the original package-name listing, then locate them in the actual
    # installed TOCs' FIoChunkId tables independently of filename visibility.
    archive = EV/"Dock288-20261101/normal/288-toc.csv"
    chunk_ids = {part:{} for part in NAMES}
    wanted = {Path(asset).name:part for part,asset in NAMES.items()}
    with archive.open(encoding="utf-8-sig", newline="") as stream:
        for row in csv.DictReader(stream,skipinitialspace=True):
            part = wanted.get(Path(row["Filename"]).stem)
            if part and row["ChunkType"] in ("ExportBundleData","BulkData"):
                chunk_ids[part][row["ChunkType"]] = bytes.fromhex(row["ChunkId"])
    assert all(set(values) == {"ExportBundleData","BulkData"} for values in chunk_ids.values())
    owners = {part:{kind:[] for kind in values} for part,values in chunk_ids.items()}
    root = Path(install["target"])
    hashes = {k:v for k,v in install["hashes"].items() if k.endswith(".utoc")}
    main = "WayfarerCandidate-Windows.utoc"
    for name,sha in hashes.items():
        toc = root/name
        assert game.digest(toc) == sha
        raw = toc.read_bytes()
        entries = chunk_table(raw)
        for part,values in chunk_ids.items():
            for kind,key in values.items():
                if key in entries:
                    owners[part][kind].append(toc.name)
                    if kind == "ExportBundleData":
                        assert (Path(NAMES[part]).name+".uasset").encode()+b"\x00" in raw
    assert all(names == [main] for values in owners.values() for names in values.values()),owners
    return dict(version=826,staticSHA=game.digest(BASE/"static.json"),installedSHA=game.digest(BASE/"installed.json"),
                tocCount=len(hashes),ownerByChunk=owners,chunkIds={p:{k:c.hex() for k,c in v.items()} for p,v in chunk_ids.items()})


def run_editor(phase):
    i=1
    while (OUT/f"{phase}-{i}.log").exists():
        i+=1
    args = [str(game.engine/"UnrealEditor-Cmd.exe"),game.project,"-run=pythonscript","-script="+str(COMMAND),*game.guard.FLAGS]
    env = dict(os.environ,WF_K01_OUTLET_827="1",WF_EXTERIOR_LAB=str(LAB),WF_EXTERIOR_PHASE=phase,
               WAYFARER_COMMANDLET="1",PYTHONDONTWRITEBYTECODE="1")
    with exterior.reserve("texture"):
        game.run_tool(args,game.host,f"{phase}-{i}",OUT,env)
    return game.read(OUT/(phase+".json"))


def stock():
    files = exterior.dependencies(NAMES)
    assert all(exterior.relative(p) in files for p in (*NAMES.values(),MATERIAL))
    pins = dict(owners=installed_owners(),dependencies={r.as_posix():game.digest(p) for r,p in files.items()})
    if not (OUT/"stock.json").is_file():
        exterior.observe_stop_request()
        game.guard.idle(game.host)
        exterior.OUT = OUT
        with exterior.stage(files):
            run_editor("stock")
        game.write(OUT/"stock-inputs.json",pins)
    assert game.read(OUT/"stock-inputs.json") == pins
    data = game.read(OUT/"stock.json")
    source = game.read(LAB/"SourceData/import-manifest.json")
    rows = {r["id"]:r for r in source["parts"] if r["id"] in NAMES}
    assert data.keys() == rows.keys() == NAMES.keys()
    for part,row in data.items():
        authored = rows[part]
        assert row["materials"] == [["mat_0240",MATERIAL]] and row["lods"][0]["triangles"] == [authored["triangles"]]
        local_bounds = [[v-o for v,o in zip(authored[name],authored["origin"])] for name in ("boundsMin","boundsMax")]
        assert max(abs(v-w) for a,b in zip(row["lods"][0]["bounds"],local_bounds) for v,w in zip(a,b)) < .03
    return files


def stage():
    files = stock()
    geom = OUT/"model/geometry.json"
    spec = game.read(geom)
    assert spec["parts"] == spec["assets"] and spec["parts"].keys() == NAMES.keys()
    originals = game.read(OUT/"stock.json")
    source = {r["id"]:r for r in game.read(LAB/"SourceData/import-manifest.json")["parts"] if r["id"] in NAMES}
    (OUT/"fbx").mkdir(exist_ok=True)
    hashes = {}
    for part, package in NAMES.items():
        row = spec["parts"][part]
        baseline = originals[part]["lods"][0]
        assert row["asset"] == package and row["pivot"] == source[part]["origin"]
        assert row["bindings"] == {"mat_0240":MATERIAL} and row["sourceTriangles"] == sum(baseline["triangles"])
        assert row["uvChannels"] == baseline["uv"] and row["sectionTrianglesBySlot"] == {"mat_0240":row["triangles"]}
        assert all(row["boundsLocalCm"][0][i] >= baseline["bounds"][0][i]-.03
                   and row["boundsLocalCm"][1][i] <= baseline["bounds"][1][i]+.03 for i in range(3))
        src = geom.parent/"fbx"/(Path(package).name+".fbx")
        hashes[part] = game.digest(src)
        assert hashes[part] == row["sha256"] and row["slots"] == ["mat_0240"]
        shutil.copy2(src,OUT/"fbx"/(part+".fbx"))
    shutil.copy2(geom,OUT/"geometry.json")
    pins = dict(model=game.digest(geom),fbx=hashes,stock=game.digest(OUT/"stock.json"),
                source=game.digest(OUT/"stock-inputs.json"),importer=game.digest(COMMAND))
    saved = pinned(OUT,pins)
    manifest = OUT/"bundle/files.json"
    paths = list(NAMES.values())
    if not manifest.is_file():
        exterior.OUT = OUT
        exterior.observe_stop_request()
        game.guard.idle(game.host)
        with exterior.stage(files):
            if saved:
                for asset in paths:
                    rel = exterior.relative(asset)
                    shutil.copy2(OUT/"native"/rel,game.host/rel)
            else:
                first = run_editor("import")
                reopened = run_editor("reopen")
                assert first == reopened
                for part,row in reopened.items():
                    assert row["lods"][0]["triangles"] == [spec["parts"][part]["triangles"]]
                snapshot(paths,OUT,pins)
            game.write(OUT/"asset.json",dict(asset=paths[0],cookSinglePackageNoRefs=True))
            game.bundle(OUT,Path(paths[0][6:]),"K01HullOutlet827-"+game.digest(OUT/"native-ready.json")[:12],
                        assets_only=True,extra_assets=paths[1:],container_name=CONTAINER)
    contents = game.read(manifest)
    assert set(contents) == {CONTAINER+s for s in (".pak",".ucas",".utoc")}
    assert all(game.digest(manifest.parent/k) == v for k,v in contents.items())
    lines = (manifest.parent/"io.txt").read_text("utf8").splitlines()
    actual = {line.split(' "../../../HostProject/Content/')[1].strip('"').rsplit(".",1)[0] for line in lines}
    assert actual == {p[6:] for p in paths}
    chunks = chunk_table((manifest.parent/(CONTAINER+".utoc")).read_bytes())
    owners = game.read(OUT/"stock-inputs.json")["owners"]["chunkIds"]
    expected = {v for pair in owners.values() for v in pair.values()}
    assert {c.hex() for c in chunks if c[-1] != 6} == expected and sum(c[-1]==6 for c in chunks)==1
    game.write(OUT/"stage.json",dict(baseVersion=826,cookedPackages=sorted(actual),native=game.read(OUT/"native-ready.json"),
               payloadChunkIds=sorted(expected),mounted=contents,sharedMaterial=MATERIAL,installed=False))
    return manifest


def playable():
    manifest = stage()
    base = game.read(BASE/"static.json")
    prepare_playable(Path(base["exe"]),output=OUT,build_name="K01-Hull-Outlet-B-"+game.digest(manifest)[:8],
                     release_manifest=BASE/"static.json",overlay=manifest.parent)
    receipt = OUT/"playable.json"
    data = game.read(receipt)
    launcher = Path(base["root"])/"逐光.exe"
    target = Path(data["workingDirectory"])/launcher.name
    assert game.digest(launcher) == base["hashes"][launcher.name]
    if not target.exists():
        shutil.copy2(launcher,target)
    assert game.digest(target) == base["hashes"][launcher.name]
    campaign = target.parent / "WayfarerCandidate/PlayerData/campaign-unreal.json"
    assert campaign == Path(data["isolatedSave"]) and campaign.resolve(strict=True) == campaign
    assert campaign.stat().st_nlink == 1
    image = target.read_bytes()
    assert all(s.encode("utf-16le") in image for s in ('-NoEpicPortal -notraceserver -UserDir="','PlayerData','Engine'))
    assert "WayfarerDesktopProfile".encode("utf-16le") not in image
    game.write(receipt,dict(data,launcher=str(target),launcherSha256=base["hashes"][launcher.name],baseVersion=826,
                            launcherUserDir=str(campaign.parent / "Engine"),launcherUsesDesktopProfile=False))
    return target


if __name__ == "__main__":
    if shell := shutil.which("pwsh.exe"):
        os.environ.setdefault("WF_AUDIT_POWERSHELL",shell)
    use_host_shell()
    OUT.mkdir(exist_ok=True)
    with background_scope(OUT,task="K01 isolated stern outlet rings"):
        mode = sys.argv[1]
        if mode == "stock":
            stock()
            print(OUT/"stock.json",flush=True)
        else:
            print({"stage":stage,"playable":playable}[mode](),flush=True)
