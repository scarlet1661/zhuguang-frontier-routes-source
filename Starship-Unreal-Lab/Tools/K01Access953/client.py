"""Private asset overlay on the selected K-01 and the ordinary boarding camera."""
import os
import shutil
import sys
from pathlib import Path

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from K01HullSkin948 import client as builder
from K01HullSkin943 import client as views

game,art=builder.game,builder.art
e=builder.out.parent
out=e/HERE.name
baseline=e/"K01HullSkin952"
base=Path(game.read(baseline/"selected-assets.json")["directory"])
model=out/"model"


def stage():
    rows=game.read(model/"manifest.json")["parts"]
    for r in rows.values():
        r["fbx"]=str(model/r["fbx"])
    landing=rows["batch_002_part_00281"]["asset"]
    donor=Path(game.read((e/"K01HullSkin947")/"selected-assets.json")["directory"])
    return builder.stage(prior=base,out=out,here=HERE,ancestors=(donor,),
                         packages=[r["asset"] for r in rows.values()],fresh_mesh=landing,
                         extra_recipe=dict(rows=rows),layer="z"*127+"K01Access953_116_P")


if __name__=="__main__":
    shell=shutil.which("pwsh.exe")
    if shell:os.environ.setdefault("WF_AUDIT_POWERSHELL",shell)
    art.use_host_shell()
    with art.background_scope(out,task="K-01 paired pivot forks on the boarding stair"):
        for op in sys.argv[1:]:
            if op=="stage":
                print(stage(),flush=True);continue
            dest=Path(game.read(out/"selected-assets.json")["directory"])
            if op=="wide":
                views.old.capture(dest,1080,output=out,reference=baseline/"shipping"/base.name)
            elif op=="playable":
                views.playable(dest,output=out,baseline=baseline,prefix="K01-Access953-")
            else:raise ValueError(op)
