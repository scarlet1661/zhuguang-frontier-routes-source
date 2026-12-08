"""Import only the new meshes. Reuse the approved starboard pair by native SHA."""
import os
import shutil
import sys
from pathlib import Path
from scope import LAB, BASE, OUT, REUSED, ADJUSTED
sys.path.insert(0,str(LAB/"Tools/Exterior748"))
import prepare as exterior
sys.path.insert(0,str(LAB/"Tools"))
from CargoDeck753.prepare import run_editor
game=exterior.game

def main():
    exterior.OUT=OUT
    exterior.observe_stop_request()
    assets=game.read(OUT/"geometry.json")["assets"]
    paths={k:r["asset"] for k,r in assets.items()}
    rels={k:exterior.relative(v) for k,v in paths.items()}
    inputs={k:game.digest(OUT/"fbx"/(Path(v).name+".fbx")) for k,v in paths.items()}
    if (OUT/"bundle/files.json").exists():
        assert inputs==game.read(OUT/"imported-inputs.json")
        return
    game.guard.idle(game.host)
    mats={m:"/Game/Wayfarer/Materials/Instances/MI_"+m for r in assets.values() for m in r["slots"]}
    files=exterior.dependencies(paths|mats)
    assert set(rels.values())<=files.keys()
    stock={r.as_posix():game.digest(files[r]) for r in rels.values()}
    oldfile=OUT/"original-source.json"
    if oldfile.exists():assert game.read(oldfile)==stock
    else:game.write(oldfile,stock)
    sub=OUT/"new-import"
    (sub/"fbx").mkdir(parents=True,exist_ok=True)
    first=OUT/"first-fit"
    earlier=first if (first/"native-ready.json").exists() else BASE
    retained=set(assets)-ADJUSTED if earlier==first else REUSED
    new={k:v for k,v in assets.items() if k not in retained}
    game.write(sub/"geometry.json",dict(assets=new))
    for k,r in new.items():
        fn=Path(paths[k]).name+".fbx"
        target=sub/"fbx"/fn
        if not target.exists():os.link(OUT/"fbx"/fn,target)
        assert game.digest(target)==inputs[k]
    with exterior.stage(files):
        if not (OUT/"native-ready.json").exists():
            if not (sub/"saved-new.json").is_file():
                run_editor("import",sub)
                for k in new:
                    r=rels[k]
                    dst=OUT/"native"/r
                    dst.parent.mkdir(parents=True,exist_ok=True)
                    shutil.copy2(game.host/r,dst)
                game.write(sub/"saved-new.json",{k:game.digest(OUT/"native"/rels[k]) for k in new})
            else:
                for k,h in game.read(sub/"saved-new.json").items():
                    assert game.digest(OUT/"native"/rels[k])==h
                    shutil.copy2(OUT/"native"/rels[k],game.host/rels[k])
            accepted=game.read(earlier/"native-ready.json")
            for k in retained:
                r=rels[k]
                src=earlier/"native"/r
                assert game.digest(src)==accepted[r.as_posix()] and inputs[k]==game.digest(earlier/"fbx"/(Path(paths[k]).name+".fbx"))
                dst=OUT/"native"/r
                dst.parent.mkdir(parents=True,exist_ok=True)
                shutil.copy2(src,dst)
                shutil.copy2(src,game.host/r)
            for receipt in ("native-stock","native-import"):
                merged=game.read(sub/(receipt+".json")) | {k:game.read(earlier/(receipt+".json"))[k] for k in retained}
                assert merged.keys()==assets.keys()
                game.write(OUT/(receipt+".json"),merged)
            run_editor("reopen",OUT)
            assert game.read(OUT/"native-reopen.json")==game.read(OUT/"native-import.json")
            game.write(OUT/"native-ready.json",{r.as_posix():game.digest(OUT/"native"/r) for r in rels.values()})
            game.write(OUT/"imported-inputs.json",inputs)
        else:
            assert game.read(OUT/"imported-inputs.json")==inputs
            for r in rels.values():
                dst=OUT/"native"/r
                assert game.digest(dst)==game.read(OUT/"native-ready.json")[r.as_posix()]
                shutil.copy2(dst,game.host/r)
        names=list(paths.values())
        game.write(OUT/"asset.json",dict(asset=names[0],cookSinglePackageNoRefs=True))
        game.bundle(OUT,Path(names[0][6:]),"K01CabinLockers760Cook",assets_only=True,extra_assets=names[1:],
                    container_name="zzzzzzzzzzzzK01CabinLockers_760_P")
    print("22 cabinet assets assembled and cooked",flush=True)

if __name__=="__main__":main()

