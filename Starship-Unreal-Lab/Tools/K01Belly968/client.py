"""Bake the two visual assets on top of MAIN967 and reuse its ordinary Shipping inspection."""
import sys,os,shutil
from pathlib import Path
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent))
from K01Belly967 import client as prior
from K01Belly966 import client as capture
from K01HullSkin948.client import stage
game,art=prior.game,prior.art
out=prior.out.parent/here.name
base=Path(game.read(prior.out/"selected-assets.json")["directory"])

def bake():
    rows={k:dict(r,fbx=str(out/"model"/r["fbx"])) for k,r in game.read(out/"model/manifest.json")["parts"].items()}
    permitted={"part_02488":"/Game/K01ShellMatch830/Meshes/part_02488",
               "batch_005_part_01125":"/Game/Wayfarer/Meshes/batch_005_part_01125"}
    assert {k:r["asset"] for k,r in rows.items()}==permitted
    src=(out.parent/"K01LiftDeck958/native_import.py").read_text("utf8")
    guard='assert path=="/Game/Wayfarer/Meshes/"+name'
    assert src.count(guard)==1
    native=out/"native_import.py"
    native.write_bytes(src.replace(guard,"assert path=="+repr(permitted)+"[name]").encode())
    mounted=game.read(base/"mounted/files.json")
    donors=[]
    for f in out.parent.glob("K01*/assets/*/bundle/files.json"):
        entries=game.read(f)
        rank=next((len(k)-len(k.lstrip("z")) for k,v in entries.items()
                   if k.endswith(".ucas") and mounted.get(k)==v),None)
        if rank is not None:donors.append((rank,f.parents[1]))
    # The material change in 941 supersedes the FBX's original bindings.
    parents=tuple(p for _,p in sorted(donors,reverse=True))
    return stage(prior=base,out=out,here=here,layer="z"*141+"Belly968_130_P",
                 ancestors=parents,packages=list(permitted.values()),extra_recipe={"rows":rows},native_script=native)

if __name__=="__main__":
    if shell:=shutil.which("pwsh.exe"):os.environ.setdefault("WF_AUDIT_POWERSHELL",shell)
    art.use_host_shell()
    with art.background_scope(out,task="Boarding shoulder and sill underside. Isolated client"):
        for mode in sys.argv[1:]:
            if mode=="stage":bake()
            else:
                capture.out=out
                capture.record(Path(game.read(out/"selected-assets.json")["directory"]),mode)
