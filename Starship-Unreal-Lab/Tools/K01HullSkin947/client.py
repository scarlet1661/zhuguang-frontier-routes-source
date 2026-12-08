"""Layer the three finishes onto the selected MAIN946 isolated client."""
from contextlib import ExitStack
from pathlib import Path
import hashlib,json,os,re,shutil,sys

here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent))
from K01HullSkin946 import client as last
from K01HullSkin947.paint import make

game,art=last.game,last.art
exterior=last.last.exterior
out=last.out.parent/here.name
e=out.parent
prior=Path(game.read(last.out/"selected-assets.json")["directory"])
root="/Game/K01HullSkin947/"
landing="/Game/Wayfarer/Meshes/batch_002_part_00281"
layer="z"*121+"K01HullSkin947_110_P"

def stage():
    out.mkdir(parents=True,exist_ok=True)
    with exterior.reserve("texture"):
        bounds=make(out)
    fwd=Path(game.read(e/"K01AftWell929/selected-assets.json")["directory"])
    fr=game.read(fwd/"recipe.json")["rows"]["SM_K01_ForwardShell829"]
    stock="/Game/K01ShellMatch830/Materials/MI_K01_"
    floor="/Game/Wayfarer/Materials/Instances/MI_mat_0031"
    skin="/Game/K01HullSkin941/"
    surfaces=[dict(name="NumberedSide",asset=stock+"Starboard",cell=0),
              dict(name="SternCrown",asset=skin+"MI_part_02484_K01_Sage",cell=1),
              dict(name="LandingTread",asset=floor,cell=3,target=root+"MI_LandingTread")]
    trim={}
    for slot in ("K01_Ivory","K01_SkirtMetal","K01_FootSteel"):
        name="Threshold"+slot[4:]
        trim[slot]=root+"MI_"+name
        surfaces.append(dict(name=name,asset=fr["slotAssets"][slot],target=trim[slot],cell=2))
    meshes={fr["asset"]:dict(override=trim,before=fr["slotAssets"],triangles=fr["triangles"]),
            landing:dict(override={"mat_0031":root+"MI_LandingTread"},before={"mat_0031":floor},triangles=12)}
    image=out/"T_K01_FormedFinish.png"
    donor_roots={"K01ShellMatch830":e/"K01ShellMatch830/assets/539f2259009c/native",
                 "K01Windshield831":e/"K01Windshield831/assets/2e27fa1a4817/native",
                 "K01HullSkin941":prior/"native/Content/K01HullSkin941"}
    todo=[r["asset"] for r in surfaces]+list(meshes)
    inputs={}
    while todo:
        asset=todo.pop()
        if asset in inputs:continue
        owner,sep,rel=asset[6:].partition("/")
        if not sep and owner in donor_roots:continue
        if asset==fr["asset"]:
            source=fwd/"native/K01Windshield831/SM_K01_ForwardShell829.uasset"
        elif owner in donor_roots:
            source=(donor_roots[owner]/rel).with_suffix(".uasset")
        else:
            source=art.LAB/exterior.relative(asset)
        if source.with_suffix("").is_dir():
            continue
        assert source.is_file(),(asset,source)
        inputs[asset]=source
        for ref in set(re.findall(rb"/Game/[A-Za-z0-9_/-]+",source.read_bytes())):
            todo.append(ref.decode())
    recipe=dict(surfaces=surfaces,meshes=meshes,bounds=bounds,png=game.digest(image),
                base=game.digest(prior/"mounted/files.json"),
                importer=game.digest(here/"native.py"),inputs={a:game.digest(p) for a,p in sorted(inputs.items())})
    key=hashlib.sha256(json.dumps(recipe,sort_keys=True).encode()).hexdigest()[:12]
    dest=out/"assets"/key
    dest.mkdir(parents=True,exist_ok=True)
    game.write(dest/"recipe.json",recipe)
    shutil.copy2(image,dest/image.name)
    if not (dest/"bundle/files.json").exists():
        stockfiles={exterior.relative(a):p for a,p in inputs.items() if p==art.LAB/exterior.relative(a)}
        exterior.OUT=dest
        with exterior.reserve("cook"),exterior.stage(stockfiles),ExitStack() as stack:
            game.guard.idle(game.host)
            for a,p in inputs.items():
                rel=exterior.relative(a)
                if rel in stockfiles:continue
                target=game.host/rel
                assert not target.exists(),target
                dirs=[d for d in target.parents if not d.exists()]
                for d in reversed(dirs):
                    d.mkdir();stack.callback(d.rmdir)
                shutil.copy2(p,target);stack.callback(target.unlink,missing_ok=True)
            private=game.host/"Content/K01HullSkin947"
            assert not private.exists()
            try:
                for phase in ("create","reopen"):
                    env=dict(os.environ,WF_947_PHASE=phase,WF_947_HOST=str(game.host),WF_947_OUT=str(dest),WAYFARER_COMMANDLET="1")
                    game.run_tool([str(game.engine/"UnrealEditor-Cmd.exe"),game.project,"-run=pythonscript","-script="+str(here/"native.py"),*game.guard.FLAGS],game.host,phase,dest,env)
                created=game.read(dest/"create.json")
                assert created==game.read(dest/"reopen.json")
                names=created["packages"]
                game.write(dest/"asset.json",dict(asset=names[0],cookSinglePackageNoRefs=True))
                game.bundle(dest,Path(names[0][6:]),"K01HullSkin947_"+key,assets_only=True,extra_assets=names[1:],container_name=layer)
                entries={s.split(' "../../../HostProject/Content/')[1].rstrip('"').rsplit('.',1)[0]
                         for s in (dest/"bundle/io.txt").read_text().splitlines()}
                assert entries=={p[6:] for p in names}
                for name in names:
                    rel=exterior.relative(name)
                    if name.startswith(root):continue
                    saved=dest/"native"/rel
                    saved.parent.mkdir(parents=True,exist_ok=True)
                    shutil.copy2(game.host/rel,saved)
            finally:
                if private.exists():
                    saved=dest/("native/Content/K01HullSkin947" if (dest/"bundle/files.json").exists() else "partial-"+str(os.getpid()))
                    saved.parent.mkdir(parents=True,exist_ok=True)
                    private.rename(saved)
    art.packet(prior/"mounted",dest/"bundle",dest/"mounted")
    game.write(out/"selected-assets.json",dict(directory=str(dest),base=str(prior),overlay=layer))
    return dest,trim

if __name__=="__main__":
    if shell:=shutil.which("pwsh.exe"):os.environ.setdefault("WF_AUDIT_POWERSHELL",shell)
    art.use_host_shell()
    with art.background_scope(out,task="K01 numbered skin, transom crown and threshold coating"):
        dest,trim=stage()
        slots={s:a+"."+a.rsplit("/",1)[-1] for s,a in trim.items()}
        last.last.prev.base.old.capture(dest,1080,output=out,reference=last.out/"shipping"/prior.name,material_overrides={"forward":slots})
        last.last.prev.base.playable(dest,output=out,baseline=last.out,prefix="K01-HullSkin947-")
