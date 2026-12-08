"""Add the two static parts independently to the reviewed G1b ship, then assemble both."""
import os
from pathlib import Path
import subprocess

from reveal_revision import ART, HERE, LAB, LOW, NEWUP, OLDLOW, OUT as BASE, UP, read, sha, write

OUT = BASE.parent / "TL26Batch04RampLips"
PACKS = {
    "Sill": ("candidate-b4-g1c-sill-cover-lip", "78363557", "891606b8", "9fb1221e"),
    "Head": ("candidate-b4-g1d-head-cover-lip", "2919144c", "584a1457", "09ba5896"),
}

def prepare(name):
    pack, prefix, commit, mesh_prefix = PACKS[name]
    folder = ART / pack
    handoff = ART / ("handoff-" + pack.removeprefix("candidate-") + ".json")
    hand = read(handoff)
    manifest = folder / "SHA256SUMS.txt"
    manifest_sha = sha(manifest)
    assert manifest_sha.startswith(prefix) and manifest_sha == hand["deliver"]["sha256sums"]
    assert not any(hand["flags"].values())
    files = {}
    for line in manifest.read_text(encoding="utf-8-sig").splitlines():
        value, rel = line.split(maxsplit=1)
        path = Path(rel.lstrip("*"))
        assert not path.is_absolute() and ".." not in path.parts and path not in files
        assert sha(folder/path) == value, path
        files[path] = value
    assert set(files) == {p.relative_to(folder) for p in folder.rglob("*") if p.is_file() and p != manifest}
    assert len(files)+1 == hand["deliver"]["files"]
    full_commit = subprocess.check_output(["git","-C",str(ART),"rev-parse","--verify",commit+"^{commit}"],text=True).strip()
    mount = read(folder/"data/mount.json")
    part = "SM_TL26_Boarding" + name + "Lip"
    assert mount["part"] == part and mount["triangles"] == 6 and mount["slot"] == "MI_TL26_Surface"
    assert mount["collision"].startswith("none") and mount["mechanism"].startswith("none")
    assert mount["transformRows"] == [[int(i==j) for j in range(4)] for i in range(4)]
    assert files[Path(mount["file"])] == mount["sha256"] and mount["sha256"].startswith(mesh_prefix)
    assert tuple((folder/"fbx").glob("*.fbx")) == (folder/mount["file"],)
    reference = read(BASE/"selection.json")
    before = reference["after"]
    assert len(before) == 47 and before[UP]["sha256"] == NEWUP and before[LOW]["sha256"] == OLDLOW
    assert part not in before
    spec = dict(part=part, pack=pack, file=pack+"/"+mount["file"], sha256=mount["sha256"], triangles=6,
                slot=mount["slot"], asset="/Game/Wayfarer/InspectionTL26Ramp"+name+"Lip/Meshes/"+part)
    out = OUT/name.lower()
    write(out/"package-receipt.json",dict(manifest=manifest_sha,verifiedEntries=len(files),commit=full_commit,
          handoffSHA256=sha(handoff),fbx=spec["sha256"],mount=mount))
    write(out/"selection.json",dict(before=before,after={**before,part:spec},imports=[spec],
          baselineSelectionSHA256=sha(BASE/"selection.json"),collisionSHA256=reference["collisionSHA256"]))
    return spec

def combine():
    base = read(BASE/"selection.json")
    after = dict(base["after"])
    mounted = dict(read(BASE/"mounted/files.json"))
    bundle_dir = OUT/"mounted"
    bundle_dir.mkdir(exist_ok=True)
    all_dirs = [BASE/"mounted"]
    for name in PACKS:
        child = OUT/name.lower()
        spec, = read(child/"selection.json")["imports"]
        after[spec["part"]] = spec
        all_dirs.append(child/"bundle")
        additions = read(child/"bundle/files.json")
        assert not additions.keys() & mounted.keys()
        mounted.update(additions)
    for folder in all_dirs:
        for filename,value in read(folder/"files.json").items():
            assert Path(filename).name == filename and sha(folder/filename) == value
            dst = bundle_dir/filename
            if not dst.exists():
                os.link(folder/filename,dst)
            assert sha(dst) == value
    write(bundle_dir/"files.json",mounted)
    assert len(after)==49 and sum(v["triangles"] for v in after.values())==25629
    write(OUT/"selection.json",dict(before=base["after"],after=after,collisionSHA256=base["collisionSHA256"]))

def stage():
    from TL26Survey.batch03.stage import stage as stage_one
    for name in PACKS:
        out = OUT/name.lower()
        os.environ["WF_TL26_COVER_LIP"] = name
        prepare(name)
        stage_one(out,BASE,LAB/"Automation/Work"/("TL26Ramp"+name+"LipHost"),HERE/"lips",
                  "TL26Ramp"+name+"LipCook","zzzzzzzTL26Ramp"+name+"Lip_P",lambda:prepare(name))
    combine()

if __name__ == "__main__":
    stage()
