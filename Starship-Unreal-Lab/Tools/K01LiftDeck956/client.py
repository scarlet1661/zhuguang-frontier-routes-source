"""Overlay the one deck FBX onto MAIN955's playable client and reuse its camera and save."""
from pathlib import Path
import json
import os
import shutil
import subprocess
import sys

here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent))
from K01Mast955 import client as mast

game,art=mast.game,mast.art
out=mast.out.parent/here.name
base=Path(game.read(mast.out/"selected-assets.json")["directory"])
before=mast.out/"shipping"/base.name


def stage():
    folder=out/"model"
    rows={k:dict(v,fbx=str(folder/v["fbx"])) for k,v in game.read(folder/"manifest.json")["parts"].items()}
    dest=mast.previous.prior.builder.stage(prior=base,out=out,here=here,
        packages=[v["asset"] for v in rows.values()],native_script=mast.previous.prior.HERE/"native.py",
        extra_recipe={"rows":rows},layer="z"*131+"LiftDeck956_120_P")
    mast.previous.playable(dest,output=out,baseline=mast.out,prefix="K01-LiftDeck956-")
    return dest


def capture(dest,height):
    reference=game.read(before/str(height)/"capture_summary.json")
    folder=out/"shipping"/dest.name/str(height)
    tool=here.parents[2]/"交付包/Antigravity-逐光美术/红隼登船梯换机位免重编/access953_review.py"
    poses="1:stair.png" if height==1080 else "0.89:raising.png+0:stowed.png+1:deployed.png"
    if not (folder/"capture_summary.json").exists():
        subprocess.run([sys.executable,"-X","utf8",str(tool),"capture","--mount",str(dest/"mounted"),
            "--eye",*map(str,reference["localEye"]),"--aim",*map(str,reference["localAim"]),
            "--fov",str(reference["fov"]),"--height",str(height),"--poses",poses,"--out",str(folder)],check=True)
    q=game.read(folder/"capture_summary.json")
    for k in ("localEye","localAim","fov","seedSha256","binarySha256","height"):
        assert q[k]==reference[k],k
    assert Path(q["mountDir"])==dest/"mounted" and len(q["samples"])==len(reference["samples"])
    for actual,expected in zip(q["samples"],reference["samples"]):
        for k in ("file","camera","rotation","fov","exposure","vpWidth","vpHeight","extension"):
            assert actual[k]==expected[k],(k,actual[k],expected[k])
    phase=game.read(folder/"phase-110.json")
    assert phase["passed"] and phase["actualPackagedClient"] and not phase["personalSaveAccessed"]


if __name__=="__main__":
    if shell:=shutil.which("pwsh.exe"):os.environ.setdefault("WF_AUDIT_POWERSHELL",shell)
    art.use_host_shell()
    with art.background_scope(out,task="K-01 cargo lift deck and load-surface review"):
        dest=stage()
        print(dest,flush=True)
        for height in (1080,720):
            capture(dest,height)
