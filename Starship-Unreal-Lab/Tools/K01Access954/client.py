"""Stage the K-01 two-flight stair overlay and reuse the accepted Shipping cameras."""
import os
import shutil
import sys
from pathlib import Path

here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent))
from K01Access953 import client as prior
from K01HullSkin942 import client as wide
from K01HullSkin943.client import playable

art, game = prior.art, prior.game
out=prior.e / here.name
base=Path(game.read(prior.out/"selected-assets.json")["directory"])
rows=game.read(out/"model/manifest.json")["parts"]

def stage():
    meshes={k:dict(v,fbx=str(out/"model"/v["fbx"])) for k,v in rows.items()}
    return prior.builder.stage(prior=base,out=out,here=here,packages=[r["asset"] for r in rows.values()],
        native_script=prior.HERE/"native.py", extra_recipe={"rows":meshes},layer="z"*128+"Access954_117_P")

def close(dest,height):
    observer=prior.out/"observer"
    binary=observer/game.read(observer/"build.json")["binary"]
    result=out/"detail"/dest.name/str(height)
    before=prior.out/"detail/after"/base.name
    if height!=1080:before=before/str(height)
    baseline=game.read(before/"verified.json")["samples"]
    def check(metrics):
        actual=metrics["samples"]
        assert metrics["normalEntry"] and metrics["normalSessionUnchanged"] and len(actual)==len(baseline)
        for s,p in zip(actual,baseline,strict=True):
            for k in ("file","camera","rotation","fov","exposure","vpHeight","vpWidth","extension"):
                assert s[k]==p[k],(k,s[k],p[k])
            assert s["parts"].keys()==p["parts"].keys()
            for k,part in s["parts"].items():
                wanted=p["parts"][k].copy()
                row=rows.get("batch_002_"+k)
                if row:wanted["triangles"]=row["triangles"]
                assert part==wanted,(k,part,wanted)
    if not (result/"phase-110.json").exists():
        os.environ[art.BASE_ONLY]="0"
        game.capture("Distribution725",binary=binary,folder=result,bundle_dir=dest/"mounted",seed=art.SEED,
                     base_version=821,height=height,fixed_step=True,expected_images=[s["file"] for s in baseline],
                     distribution_check=check,shipping_symbols=wide.previous.symbols)
    record=game.read(result/"phase-110.json")
    assert record["passed"] and record["actualPackagedClient"] and not record["personalSaveAccessed"]
    check(record["presentationMetrics"])

if __name__=="__main__":
    if shell:=shutil.which("pwsh.exe"):os.environ.setdefault("WF_AUDIT_POWERSHELL",shell)
    art.use_host_shell()
    with art.background_scope(out,task="K-01 folded stringers, round grips and tread nosings"):
        for op in sys.argv[1:]:
            if op=="stage":
                print(stage(),flush=True)
                continue
            dest=Path(game.read(out/"selected-assets.json")["directory"])
            if op=="wide":
                wide.capture(dest,1080,output=out,reference=prior.out/"shipping"/base.name)
            elif op in ("720","1080"):close(dest,int(op))
            elif op=="playable":playable(dest,output=out,baseline=prior.out,prefix="K01-Access954-")
            else:raise ValueError(op)
