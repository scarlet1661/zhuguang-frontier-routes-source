"""Stage only the two shared metal insert meshes. Photograph the three changed apertures."""
import os
from pathlib import Path
import shutil
import subprocess
import sys

here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent))
from K01RoofFair986 import client as prior
from K01Spine983.client import mounted_parents,rooftop
from K01HullSkin948.client import stage,exterior
from K01Rail970.review import playable

art,game=prior.art,prior.game
ev=prior.out.parent
out=ev/here.name
base=Path(game.read(prior.out/"selected-assets.json")["directory"])

def bake():
    rows=game.read(out/"model/manifest.json")["parts"]
    donor=Path(game.read(ev/"K01Port18Study/selected-assets.json")["directory"])
    current=game.read(base/"mounted/files.json")
    assert all(current.get(k)==h for k,h in game.read(donor/"bundle/files.json").items())
    old=game.read(donor/"recipe.json")["rows"]
    # The original 922 archive kept its two meshes under native/Wayfarer, rather
    # than native/Content/Wayfarer/Meshes. Give the stager the exact original bytes.
    source=out/"inputs"
    parents=mounted_parents(base)
    for name,row in rows.items():
        original=old[name.removeprefix("batch_013_")]
        assert (row["asset"],row["baseSha256"])==(original["asset"],original["sha256"])
        src=donor/"native/Wayfarer"/(name+".uasset")
        dest=source/"native"/exterior.relative(row["asset"])
        dest.parent.mkdir(exist_ok=True,parents=True)
        if not dest.is_file():shutil.copy2(src,dest)
        assert game.digest(src)==game.digest(dest)
        row["fbx"]=str(out/"model"/row["fbx"])
    return stage(prior=base,out=out,here=here,ancestors=[source,*parents],
                 layer="z"*160+"RoofPetals987_149_P",packages=[r["asset"] for r in rows.values()],
                 dependencies=sorted({p for r in rows.values() for p in r["slotAssets"].values()}),
                 extra_recipe={"rows":rows},native_script=ev/"K01LiftDeck958/native_import.py")

if __name__=="__main__":
    if shell:=shutil.which("pwsh.exe"):os.environ.setdefault("WF_AUDIT_POWERSHELL",shell)
    art.use_host_shell()
    with art.background_scope(out,task="Six-petal K-01 manoeuvring inserts; original MAIN986 roof camera"):
        for op in sys.argv[1:]:
            if op=="stage":
                bake()
                continue
            m=Path(game.read(out/"selected-assets.json")["directory"])
            if op in ("720","1080"):
                rooftop(m,int(op),output=out,before_dir=prior.out/"shipping"/base.name/op,
                        hull_info=game.read(prior.out/"model/hatches.json"))
            elif op=="detail":
                config=out/"detail-view.json"
                game.write(config,dict(eye=[300,378,453],aim=[397,282,331],fov=35,height=1080,
                           poses=[dict(extension=1.,file="ground.png")]))
                subprocess.run([sys.executable,"-X","utf8",str(ev/"K01LiftDeck960/capture.py"),"capture",
                                "--obs",str(ev/"K01LiftDeck965/observer"),"--mount",str(m/"mounted"),
                                "--config",str(config),"--out",str(out/"detail"/m.name)],check=True)
            elif op=="playable":playable(out=out,sel=m,previous_out=prior.out,prefix="K01-RoofPetals987-")
            else:raise ValueError(op)
