"""Apply the two new maps to the selected 942 client and photograph its unchanged mesh."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import sys
import uuid

here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent))
from K01HullSkin942 import client as old
from K01HullSkin943 import paint

art,game,exterior=old.art,old.game,old.exterior
out=old.out.parent/here.name
prior=Path(game.read(old.out/"selected-assets.json")["directory"])
reference=old.out/"shipping"/prior.name
layer="z"*115+"K01HullSkin943_106_P"

def stage():
    out.mkdir(parents=True,exist_ok=True)
    with exterior.reserve("texture"):
        paint.make(prior,out)
    names=(paint.MASK,paint.SLOPE)
    recipe={name:game.digest(out/(name+".png")) for name in names}
    recipe.update(baseline=game.digest(prior/"mounted/files.json"),importer=game.digest(here/"native.py"))
    key=hashlib.sha256(json.dumps(recipe,sort_keys=True).encode()).hexdigest()[:12]
    dest=out/"assets"/key
    dest.mkdir(exist_ok=True,parents=True)
    game.write(dest/"recipe.json",recipe)
    assets=[old.root+name for name in names]
    for name in names:
        shutil.copy2(out/(name+".png"),dest/(name+".png"))
    if not (dest/"bundle/files.json").exists():
        with exterior.reserve("cook"):
            game.guard.idle(game.host)
            private=game.host/"Content/K01HullSkin941"
            assert not private.exists(),private
            private.mkdir()
            try:
                for phase in ("create","reopen"):
                    env=dict(os.environ,WF_943_DEST=str(dest),WF_943_HOST=str(game.host),WF_943_PHASE=phase,WAYFARER_COMMANDLET="1")
                    cmd=[str(game.engine/"UnrealEditor-Cmd.exe"),game.project,"-run=pythonscript","-script="+str(here/"native.py"),*game.guard.FLAGS]
                    game.run_tool(cmd,game.host,phase,dest,env)
                    assert (dest/(phase+".json")).is_file(),phase
                assert game.read(dest/"create.json")==game.read(dest/"reopen.json")
                game.write(dest/"asset.json",dict(asset=assets[0],cookSinglePackageNoRefs=True))
                game.bundle(dest,Path(assets[0][6:]),"K01HullSkin943_"+key,assets_only=True,extra_assets=assets[1:],container_name=layer)
            finally:
                target=dest/("native/Content/K01HullSkin941" if (dest/"bundle/files.json").exists() else "partial-"+uuid.uuid4().hex[:8])
                target.parent.mkdir(exist_ok=True,parents=True)
                private.rename(target)
    entries={s.split(' "../../../HostProject/Content/')[1].rstrip('"').rsplit('.',1)[0] for s in (dest/"bundle/io.txt").read_text().splitlines()}
    assert entries=={p[6:] for p in assets}
    art.packet(prior/"mounted",dest/"bundle",dest/"mounted")
    game.write(out/"selected-assets.json",dict(directory=str(dest),base=str(prior),overlay=layer))
    return dest

def playable(dest, *, output=out, baseline=old.out, prefix="K01-HullSkin943-"):
    base=game.read(baseline/"playable.json")
    art.prepare_playable(Path(base["executable"]),output=output,build_name=prefix+dest.name,
                         release_manifest=art.NORMAL/"static.json",overlay=dest/"mounted",shipping_symbols=old.previous.symbols)
    info=game.read(output/"playable.json")
    launch=Path(info["workingDirectory"])/"逐光.exe"
    if not launch.exists():
        shutil.copy2(base["launcher"],launch)
    assert game.digest(launch)==game.digest(Path(base["launcher"]))
    game.write(output/"playable.json",dict(info,launcher=str(launch),installedOnDesktop=False))

if __name__=="__main__":
    if shell:=shutil.which("pwsh.exe"):
        os.environ.setdefault("WF_AUDIT_POWERSHELL",shell)
    art.use_host_shell()
    with art.background_scope(out,task="MAIN943 shoulder skin and rolled louvre"):
        for op in sys.argv[1:]:
            if op=="stage":
                print(stage(),flush=True)
                continue
            dest=Path(game.read(out/"selected-assets.json")["directory"])
            if op=="playable":
                playable(dest)
            elif op in ("720","1080"):
                old.capture(dest,int(op),output=out,reference=reference)
            else:
                raise ValueError(op)
