"""Cook the private shoulder materials, reuse MAIN941's unchanged meshes and Shipping observer."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import sys
import uuid

here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent))
from K01HullSkin941 import client as previous
from K01HullSkin942 import paint
art,game,exterior=previous.art,previous.game,previous.exterior
out=previous.e/here.name
prior=Path(game.read(previous.out/"selected-assets.json")["directory"])
before=previous.out/"shipping-current"/("after-"+prior.name)
layer="z"*113+"K01HullSkin942_105_P"
root=previous.root

def stage():
    out.mkdir(exist_ok=True,parents=True)
    with exterior.reserve("texture"):
        paint.make(out)
    pngs=[out/(name+".png") for name in ("T_K01_ShoulderSkin_Masks","T_K01_PressedSkin_Slope")]
    src=prior/"native/Content/K01HullSkin941"
    record={p.name:game.digest(p) for p in [*pngs,here/"native.py",*sorted(src.glob("*.uasset"))]}
    record["mounted941"]=game.digest(prior/"mounted/files.json")
    key=hashlib.sha256(json.dumps(record,sort_keys=True).encode()).hexdigest()[:12]
    dest=out/"assets"/key
    dest.mkdir(exist_ok=True,parents=True)
    game.write(dest/"recipe.json",record)
    for f in pngs:
        shutil.copy2(f,dest/f.name)
    assets=[root+"M_K01_ShoulderSkin",*(root+p.stem for p in pngs),*(root+p.stem for p in sorted(src.glob("MI*.uasset")))]
    if not (dest/"bundle/files.json").exists():
        deps=game.read(previous.e/"K01Cowl834/assets/1b938bf40934/recipe.json")["dependencies"]
        paths={Path(rel):art.LAB/rel for rel in deps}
        assert all(game.digest(file)==deps[rel.as_posix()] for rel,file in paths.items())
        paths.update(exterior.dependencies({previous.parent:previous.parent}))
        exterior.OUT=dest
        with exterior.reserve("cook"),exterior.stage(paths):
            game.guard.idle(game.host)
            private=game.host/"Content/K01HullSkin941"
            assert not private.exists(),private
            shutil.copytree(src,private)
            try:
                for phase in ("create","reopen"):
                    env=dict(os.environ,WF_SKIN942=str(dest),WF_SKIN942_HOST=str(game.host),WF_SKIN942_PHASE=phase,WAYFARER_COMMANDLET="1")
                    cmd=[str(game.engine/"UnrealEditor-Cmd.exe"),game.project,"-run=pythonscript","-script="+str(here/"native.py"),*game.guard.FLAGS]
                    game.run_tool(cmd,game.host,phase,dest,env)
                    assert (dest/(phase+".json")).is_file(),phase
                assert game.read(dest/"create.json")==game.read(dest/"reopen.json")
                game.write(dest/"asset.json",dict(asset=assets[0],cookSinglePackageNoRefs=True))
                game.bundle(dest,Path(assets[0][6:]),"K01HullSkin942_"+key,assets_only=True,extra_assets=assets[1:],container_name=layer)
            finally:
                native=dest/("native/Content/K01HullSkin941" if (dest/"bundle/files.json").exists() else "partial-"+uuid.uuid4().hex[:8])
                native.parent.mkdir(exist_ok=True,parents=True)
                private.rename(native)
    entries={s.split(' "../../../HostProject/Content/')[1].rstrip('"').rsplit('.',1)[0] for s in (dest/"bundle/io.txt").read_text().splitlines()}
    assert entries=={a[6:] for a in assets}
    art.packet(prior/"mounted",dest/"bundle",dest/"mounted")
    game.write(out/"selected-assets.json",dict(directory=str(dest),base=str(prior),overlay=layer))
    return dest

def capture(dest,height,*,output=out,reference=before,material_overrides=None,triangle_overrides=None):
    folder=output/"shipping"/dest.name/str(height)
    old=game.read(reference/str(height)/"captures.json")
    observer=previous.out/"observer"/game.read(previous.out/"observer/build.json")["binary"]
    names=art.WIDE+([art.ROOF] if height==1080 else [])
    mount=dest/"mounted"
    def verify(metric):
        assert metric["passed"] and metric["normalEntry"] and metric["normalSessionUnchanged"]
        assert [s["file"] for s in metric["samples"]]==names
        for s,p in zip(metric["samples"],old["samples"]):
            assert all(s[k]==p[k] for k in ("camera","rotation","fov","exposure","vpWidth","vpHeight"))
            expected=dict(p["meshParts"])
            for part,triangles in (triangle_overrides or {}).items():
                expected[part]=dict(expected[part],triangles=triangles)
            for part,slots in (material_overrides or {}).items():
                orig=expected[part]
                expected[part]=dict(orig,materials=orig["materials"]|slots)
            assert s["meshParts"]==expected
    os.environ[art.BASE_ONLY]="0"
    if not (folder/"captures.json").exists():
        game.capture("Distribution725",binary=observer,folder=folder,bundle_dir=mount,seed=art.SEED,base_version=821,
                     height=height,fixed_step=True,expected_images=names,distribution_check=verify,shipping_symbols=previous.symbols)
        game.write(folder/"inputs.json",dict(mount=game.digest(mount/"files.json"),seed=game.digest(art.SEED)))
    verify(game.read(folder/"phase-110.json")["presentationMetrics"])
    assert game.read(folder/"inputs.json")["mount"]==game.digest(mount/"files.json")

if __name__=="__main__":
    if sh:=shutil.which("pwsh.exe"):
        os.environ.setdefault("WF_AUDIT_POWERSHELL",sh)
    art.use_host_shell()
    with art.background_scope(out,task="MAIN942 red kestrel shoulder coating, louvre rim and latch wear"):
        for op in sys.argv[1:]:
            if op=="stage":
                print(stage(),flush=True)
            else:
                dest=Path(game.read(out/"selected-assets.json")["directory"])
                if op in ("720","1080"):
                    capture(dest,int(op))
                elif op=="playable":
                    exe=Path(previous.prior_client["executable"])
                    art.prepare_playable(exe,output=out,build_name="K01-HullSkin942-"+dest.name,
                                         release_manifest=art.NORMAL/"static.json",overlay=dest/"mounted",shipping_symbols=previous.symbols)
                    info=game.read(out/"playable.json")
                    launch=Path(info["workingDirectory"])/"逐光.exe"
                    if not launch.exists():
                        shutil.copy2(previous.prior_client["launcher"],launch)
                    game.write(out/"playable.json",dict(info,launcher=str(launch),installedOnDesktop=False))
                else:
                    raise ValueError(op)
