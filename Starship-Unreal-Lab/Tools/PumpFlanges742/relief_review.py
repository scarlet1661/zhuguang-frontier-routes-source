"""Cook just the two corrected flanges; mount the existing B2 bolts for the photos."""
import os
import shutil
import sys
from contextlib import ExitStack
from pathlib import Path

from review import LAB, OUT as FIRST, dependencies, game, observe_stop_request, reserve

OUT=FIRST/"relief-radius"
SCRIPTS=Path(__file__).resolve().parent


def prepare():
    drawing=LAB/"Automation/Evidence/C02FlangeStudy/b-refined/b1-b2-detail.png"
    assert game.digest(drawing)==game.read(drawing.parent/"references.json")["images"][0]["sha256"]
    prior=game.read(FIRST/"native-ready.json")
    parts=game.read(OUT/"geometry.json")["parts"]
    assert set(parts)=={"part_01702","part_01711"}
    names=["/Game/Wayfarer/Meshes/batch_009_"+k for k in parts]
    rels=[Path("Content")/(n[6:]+".uasset") for n in names]
    inputs={p.name:game.digest(p) for p in (SCRIPTS/"relief_model.py",SCRIPTS/"relief_native.py",OUT/"geometry.json")}
    for row in parts.values():
        assert all(game.digest(OUT/"fbx"/d["file"])==d["sha256"] for d in row["lods"])
    for r in rels:
        assert game.digest(FIRST/"native"/r)==prior["products"][r.as_posix()]
        assert game.digest(LAB/r)==prior["inputs"]["bindings"][r.as_posix()]
    deps=dependencies({"mat_0026","mat_0000"})
    assert all(game.digest(game.host/r)==v for r,v in deps.items() if (game.host/r).exists())
    ready=OUT/"native-ready.json"
    if ready.exists():
        cached=game.read(ready)
        assert inputs==cached["inputs"] and all(game.digest(OUT/"native"/r)==v for r,v in cached["products"].items())
        if (OUT/"bundle/files.json").exists():
            return
    game.guard.idle(game.host)
    with ExitStack() as restore:
        for r,checksum in deps.items():
            dest=game.host/r
            if not dest.exists():
                dest.parent.mkdir(exist_ok=True,parents=True)
                shutil.copy2(LAB/r,dest)
                assert game.digest(dest)==checksum
                restore.callback(dest.unlink,missing_ok=True)
        imported=OUT/"import.json"
        reuse=imported.is_file() and all((OUT/"native"/r).is_file() for r in rels)
        for r in rels:
            dest=game.host/r
            if dest.exists():
                assert game.digest(dest)==prior["inputs"]["bindings"][r.as_posix()]
                hold=OUT/"host-original"/r.name
                hold.parent.mkdir(exist_ok=True)
                assert not hold.exists()
                os.replace(dest,hold)
                restore.callback(os.replace,hold,dest)
            dest.parent.mkdir(exist_ok=True,parents=True)
            restore.callback(dest.unlink,missing_ok=True)
            shutil.copy2((OUT if reuse else FIRST)/"native"/r,dest)
        for phase in ("import","reopen"):
            if (phase=="import" and reuse) or (phase=="reopen" and ready.is_file()):
                continue
            command=[str(game.engine/"UnrealEditor-Cmd.exe"),game.project,"-run=pythonscript",
                     "-script="+str(SCRIPTS/"relief_native.py"),*game.guard.FLAGS]
            label=phase
            for i in range(2,100):
                if not (OUT/(label+".log")).exists(): break
                label=f"{phase}-r{i}"
            receipt=OUT/(phase+".json")
            if receipt.exists():
                receipt.rename(OUT/(label+"-prior-receipt.json"))
            with reserve("texture"):
                game.run_tool(command,game.host,label,OUT,dict(os.environ,WF_B2_LAB=str(LAB),
                              WF_B2_RELIEF_PHASE=phase,WAYFARER_COMMANDLET="1",PYTHONDONTWRITEBYTECODE="1"))
            assert receipt.is_file(),phase
            if phase=="import":
                for r in rels:
                    target=OUT/"native"/r
                    target.parent.mkdir(exist_ok=True,parents=True)
                    shutil.copy2(game.host/r,target)
        assert game.read(imported)==game.read(OUT/"reopen.json")
        products={r.as_posix():game.digest(OUT/"native"/r) for r in rels}
        assert all(game.digest(game.host/r)==products[r.as_posix()] for r in rels)
        game.write(ready,dict(inputs=inputs,products=products))
        game.write(OUT/"asset.json",dict(asset=names[0],cookSinglePackageNoRefs=True))
        game.bundle(OUT,Path(names[0][6:]),"PumpFlanges742RadiusedCook",extra_assets=names[1:],
                    assets_only=True,container_name="zzzzPumpFlanges742_44_P")
    assert all(game.digest(LAB/r)==prior["inputs"]["bindings"][r.as_posix()] for r in rels)


def capture(height):
    stage=OUT/"combined"
    stage.mkdir(exist_ok=True)
    files={}
    for root in (FIRST,OUT):
        folder=root/"bundle"
        for name,checksum in game.read(folder/"files.json").items():
            target=stage/name
            assert Path(name).name==name and name not in files and game.digest(folder/name)==checksum
            if not target.exists(): os.link(folder/name,target)
            assert game.digest(target)==checksum
            files[name]=checksum
    game.write(stage/"files.json",files)
    dst=OUT/"shipping"/str(height)
    base=FIRST/"shipping"/str(height)
    if not (dst/"captures.json").is_file():
        game.capture("PumpCore737",folder=dst,bundle_dir=stage,height=height,seed=base/"crew-seed.json",
                     base_version=741,fixed_step=True,expected_images=["pump-ready.png","pump-withdraw.png"])
    original,actual=[game.read(p/"captures.json") for p in (base,dst)]
    assert (original["clientSha256"],original["samples"])==(actual["clientSha256"],actual["samples"])
    assert game.digest(base/"crew-seed.json")==game.digest(dst/"crew-seed.json")


if __name__=="__main__":
    observe_stop_request()
    for arg in sys.argv[1:]:
        if arg=="prepare": prepare()
        elif arg in ("720","1080"): capture(int(arg))
        else: raise ValueError(arg)
