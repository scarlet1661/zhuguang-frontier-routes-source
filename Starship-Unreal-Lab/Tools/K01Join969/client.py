"""Replace just the shoulder mesh on the approved MAIN968 isolated mount."""
import os,shutil,sys,subprocess
from pathlib import Path
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent))
from K01Belly968 import client as prior
from K01HullSkin948.client import stage
game,art,cap=prior.game,prior.art,prior.capture
out=prior.out.parent/here.name
base=Path(game.read(prior.out/"selected-assets.json")["directory"])
def bake():
    rows=game.read(out/"model/manifest.json")["parts"]
    assert set(rows)=={"part_02488"}
    r=rows["part_02488"]
    assert r["baseSha256"]==game.read(base/"recipe.json")["rows"]["part_02488"]["sha256"]
    r["fbx"]=str(out/"model"/r["fbx"])
    mounted=game.read(base/"mounted/files.json");parents=[]
    for f in out.parent.glob("K01*/assets/*/bundle/files.json"):
        rank=next((len(k)-len(k.lstrip("z")) for k,v in game.read(f).items()
                   if k.endswith(".ucas") and mounted.get(k)==v),None)
        if rank is not None:parents.append((rank,f.parents[1]))
    return stage(prior=base,out=out,here=here,layer="z"*142+"Join969_131_P",
                 ancestors=tuple(p for _,p in sorted(parents,reverse=True)),
                 packages=[r["asset"]],extra_recipe={"rows":rows},native_script=prior.out/"native_import.py")
def capture(dest,ht):
    shots=out/"shipping"/dest.name/str(ht)
    if (shots/"capture_summary.json").is_file():return
    cam=game.read(prior.out/"detail-plan.json");cam["height"]=ht
    cam["poses"]=cam["poses"][:3]
    config=out/f"plan-{ht}.json";game.write(config,cam)
    subprocess.run([sys.executable,"-X","utf8",str(out.parent/"K01LiftDeck960/capture.py"),
        "capture","--obs",str(cap.obs),"--mount",str(dest/"mounted"),"--config",str(config),"--out",str(shots)],check=True)
if __name__=="__main__":
    if shell:=shutil.which("pwsh.exe"):os.environ.setdefault("WF_AUDIT_POWERSHELL",shell)
    art.use_host_shell()
    with art.background_scope(out,task="Boarding shoulder and rub rail joint. Isolated Shipping"):
        dest=bake()
        for ht in (1080,720):capture(dest,ht)
