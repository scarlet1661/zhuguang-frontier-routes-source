"""Cook the corrected door together with the already reopened, byte-identical latch."""
import os
from pathlib import Path
import shutil
from isolate import OUT, game, exterior
from CargoDeck753.prepare import run_editor

def finish():
    fit=OUT/"paint-match"
    door="part_02273"
    latch="part_01213"
    geo=game.read(fit/"geometry.json")["assets"]
    first=game.read(OUT/"geometry.json")["assets"]
    assert geo[latch]==first[latch]
    names={p:r["asset"] for p,r in geo.items()}
    rels={p:exterior.relative(n) for p,n in names.items()}
    inputs={p:game.digest(fit/"fbx"/(Path(n).name+".fbx")) for p,n in names.items()}
    assert inputs[latch]==game.read(OUT/"imported-inputs.json")[latch]
    if (fit/"bundle/files.json").exists():
        assert game.read(fit/"imported-inputs.json")==inputs
        return
    exterior.OUT=fit
    exterior.observe_stop_request()
    game.guard.idle(game.host)
    mats={s:"/Game/Wayfarer/Materials/Instances/MI_"+s for r in geo.values() for s in r["slots"]}
    with exterior.stage(exterior.dependencies({**names,**mats})):
        if not (fit/"native-ready.json").exists():
            assert "WF_VISUAL_STUDY_PART" not in os.environ
            os.environ["WF_VISUAL_STUDY_PART"]=door
            try:
                run_editor("import",fit)
            finally:
                os.environ.pop("WF_VISUAL_STUDY_PART")
            for name in ("native-stock","native-import"):
                observed=game.read(fit/(name+".json"))
                assert list(observed)==[door]
                observed[latch]=game.read(OUT/(name+".json"))[latch]
                game.write(fit/(name+".json"),observed)
            src=OUT/"native"/rels[latch]
            assert game.digest(src)==game.read(OUT/"native-ready.json")[rels[latch].as_posix()]
            shutil.copy2(src,game.host/rels[latch])
            for rel in rels.values():
                dst=fit/"native"/rel
                dst.parent.mkdir(parents=True,exist_ok=True)
                shutil.copy2(game.host/rel,dst)
            run_editor("reopen",fit)
            assert game.read(fit/"native-reopen.json")==game.read(fit/"native-import.json")
            game.write(fit/"native-ready.json",{rel.as_posix():game.digest(fit/"native"/rel) for rel in rels.values()})
            game.write(fit/"imported-inputs.json",inputs)
        else:
            assert game.read(fit/"imported-inputs.json")==inputs
            for rel in rels.values():
                assert game.digest(fit/"native"/rel)==game.read(fit/"native-ready.json")[rel.as_posix()]
                shutil.copy2(fit/"native"/rel,game.host/rel)
        game.write(fit/"asset.json",dict(asset=names[door],cookSinglePackageNoRefs=True))
        game.bundle(fit,Path(names[door][6:]),"K01CockpitLocker759PaintCook",assets_only=True,
                    extra_assets=[names[latch]],container_name="zzzzzzzzzzzK01CockpitLockerPaintA_759_P")
if __name__=="__main__":
    finish()
