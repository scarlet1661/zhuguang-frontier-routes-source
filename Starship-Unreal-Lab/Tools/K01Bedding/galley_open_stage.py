"""Build isolated door meshes and the matching hollow galley-body collider over B."""
import os
from pathlib import Path
import shutil
import sys

from galley_dining_b_stage import OUT as BASE
from CargoDeck753.prepare import run_editor
from galley_upper_client import use_host_shell
from service_wall_b3_client import background_scope, packet
from service_wall_client import LAB, exterior, game


OUT = BASE / "open-doors"
CONTACT = "/Game/Wayfarer/Meshes/batch_017_contact_0198"
NATIVE = Path(__file__).with_name("galley_open_contacts.py")
PUBLISHED = BASE / "finish/mounted"
CONTAINER = "z"*52 + "K01GalleyDoorAssembly_813_P"
VISUAL_IDS = {"part_00162","part_00171","part_00199","part_01335"}


def commandlet(phase):
    attempt = 1
    while (OUT/f"contact-{phase}-{attempt}.log").exists():
        attempt += 1
    name = f"contact-{phase}-{attempt}"
    env = dict(os.environ,WF_DECK_LAB=str(LAB),WF_DECK_PHASE=phase,
               WF_VISUAL_STUDY_DIR=str(OUT),WF_GALLEY_STAGE_DONE=name+".done",
               WAYFARER_COMMANDLET="1",PYTHONDONTWRITEBYTECODE="1")
    args = [str(game.engine/"UnrealEditor-Cmd.exe"),game.project,"-run=pythonscript","-script="+str(NATIVE),*game.guard.FLAGS]
    with exterior.reserve("texture"):
        game.run_tool(args,game.host,name,OUT,env)
    assert (OUT/(name+".done")).read_bytes() == b"ok"


def contacts():
    rel = exterior.relative(CONTACT)
    archive = BASE/"native"/rel
    original = game.read(BASE/"native-ready.json")[rel.as_posix()]
    assert game.digest(archive) == original
    pinned = OUT/"contacts-pinned.json"
    inputs = dict(source=original,script=game.digest(NATIVE),geometryBasis=game.digest(BASE/"contacts.json"))
    mesh = OUT/"native"/rel
    if pinned.exists():
        pin = game.read(pinned)
        assert pin["inputs"] == inputs and game.digest(mesh) == pin["sha256"]
        return mesh
    files = exterior.dependencies({0:CONTACT})
    files[rel] = archive
    exterior.observe_stop_request()
    game.guard.idle(game.host)
    exterior.OUT = OUT
    with exterior.stage(files):
        commandlet("import")
        commandlet("reopen")
        assert game.read(OUT/"contacts-reopen.json") == game.read(OUT/"contacts-import.json")
        mesh.parent.mkdir(parents=True,exist_ok=True)
        shutil.copy2(game.host/rel,mesh)
    game.write(pinned,dict(inputs=inputs,sha256=game.digest(mesh)))
    return mesh


def stage():
    collider = contacts()
    model = OUT / "model"
    changes = game.read(model/"geometry.json")["assets"]
    assert set(changes) == VISUAL_IDS
    base_native = game.read(BASE/"native-ready.json")
    base_visual = game.read(BASE/"native-reopen.json")
    template_hashes = game.read(BASE/"input-hashes.json")["stock"]
    template_data = game.read(BASE/"native-stock.json")
    all_paths = [r["asset"] for r in changes.values()] + [CONTACT]
    materials = {row.get("bindings",{}).get(s,"/Game/Wayfarer/Materials/Instances/MI_"+s) for row in changes.values() for s in row["slots"]}
    files = exterior.dependencies(dict(enumerate(all_paths + sorted(materials))))
    assert all(exterior.relative(p) in files for p in all_paths+list(materials))
    adjusted = {}
    inputs = dict(base=game.digest(PUBLISHED/"files.json"),contact=game.digest(collider),
                  geometry=game.digest(model/"geometry.json"),models={},nativeBases={},
                  importer=game.digest(LAB/"Tools/CargoDeck753/native.py"))
    (OUT/"fbx").mkdir(parents=True,exist_ok=True)
    for key, row in changes.items():
        path = row["asset"]
        rel = exterior.relative(path)
        assert game.digest(BASE/"native"/rel) == base_native[rel.as_posix()]
        actual_first = template_data[key]["materials"][0][0]
        assert actual_first in row["slots"],(key,actual_first,row["slots"])
        if key in ("part_00171","part_01335"):
            files[rel] = LAB/"Automation/Evidence/YardBoom701/normal/host-before"/rel
        assert game.digest(files[rel]) == template_hashes[path]
        # Each FBX is a full replacement, built from B. The one-slot template preserves the package
        # path but removes material slots no longer used on the component after articulation.
        template = template_data[key]
        b = base_visual[key]
        assert len(b["lods"]) == len(template["lods"]) == 1 and b["screens"] == template["screens"] and b["collision"] == template["collision"]
        inputs["nativeBases"][key] = dict(closedB=base_native[rel.as_posix()],closedBtriangles=sum(b["lods"][0]["counts"]),template=template_hashes[path])
        fbx = model/"fbx"/(rel.stem+".fbx")
        inputs["models"][key] = game.digest(fbx)
        assert row["sha256"] == inputs["models"][key]
        adjusted[key] = dict(row, sourceSlots=[actual_first], sourceTriangles=sum(template["lods"][0]["counts"]))
        shutil.copy2(fbx,OUT/"fbx"/fbx.name)
    game.write(OUT/"geometry.json",dict(assets=adjusted))
    rel_contact = exterior.relative(CONTACT)
    files[rel_contact] = collider
    final = OUT/"bundle/files.json"
    snapshot = OUT/"native-ready.json"
    pinned = OUT/"input-hashes.json"
    if not final.exists():
        exterior.observe_stop_request()
        game.guard.idle(game.host)
        exterior.OUT = OUT
        with exterior.stage(files):
            if snapshot.exists():
                assert game.read(pinned) == inputs
                for rel, sha in game.read(snapshot).items():
                    old = OUT/"native"/rel
                    assert game.digest(old) == sha
                    shutil.copy2(old,game.host/rel)
            else:
                # Use an isolated commandlet's standard visual import/reopen checks.
                run_editor("import",OUT)
                assert game.read(OUT/"native-stock.json") == {k:template_data[k] for k in changes}
                run_editor("reopen",OUT)
                reopened = game.read(OUT/"native-reopen.json")
                assert reopened == game.read(OUT/"native-import.json")
                saved = {rel_contact.as_posix():game.digest(collider)}
                for key,row in changes.items():
                    rel = exterior.relative(row["asset"])
                    assert dict(reopened[key]["materials"]) == {s:row.get("bindings",{}).get(s,"/Game/Wayfarer/Materials/Instances/MI_"+s) for s in row["slots"]}
                    target = OUT/"native"/rel
                    target.parent.mkdir(parents=True,exist_ok=True)
                    shutil.copy2(game.host/rel,target)
                    saved[rel.as_posix()] = game.digest(target)
                game.write(pinned,inputs)
                game.write(snapshot,saved)
            game.write(OUT/"asset.json",dict(asset=all_paths[0],cookSinglePackageNoRefs=True))
            game.bundle(OUT,Path(all_paths[0][6:]),"K01GalleyDoor-"+game.digest(snapshot)[:12],
                        assets_only=True,extra_assets=all_paths[1:],container_name=CONTAINER)
    assert game.read(pinned) == inputs
    mounted = packet(PUBLISHED,OUT/"bundle",OUT/"mounted")
    print(mounted, game.digest(mounted/"files.json"),flush=True)


if __name__ == "__main__":
    if shell := shutil.which("pwsh.exe"):
        os.environ.setdefault("WF_AUDIT_POWERSHELL",shell)
    use_host_shell()
    OUT.mkdir(parents=True,exist_ok=True)
    with background_scope(OUT,task="K01 isolated opening appliances"):
        print(contacts(), flush=True) if sys.argv[1:] == ["contacts"] else stage()
