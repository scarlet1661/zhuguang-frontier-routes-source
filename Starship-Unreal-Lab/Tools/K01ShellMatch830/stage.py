"""Cook only the private exterior assets. Existing donor content is staged read-only."""
import hashlib
import json
import os
import shutil
import sys
from pathlib import Path
from client import HERE,LAB,OUT,exterior,game,background_scope,use_host_shell
from coatings import layout,material

FOLDER="/Game/K01ShellMatch830"
SAGE=FOLDER+"/Materials/MI_K01_Sage"


def stage():
    coatings=layout()
    donors={v["donor"]:material(k) for k,v in coatings["atlases"].items()}
    palette={material(n) for n in (*coatings["swatches"],*coatings["atlases"])}
    rows={}
    for area in ("shoulder","stern","forward","gear"):
        directory=HERE/area
        for name,spec in game.read(directory/"manifest.json")["parts"].items():
            assert name not in rows
            mesh=(directory/spec["fbx"]).resolve(strict=True)
            assert mesh.is_relative_to(directory) and game.digest(mesh)==spec["sha256"]
            rows[name]={k:spec[k] for k in ("sha256","triangles","boundsLocalCm","slotAssets")}
            rows[name]["slotAssets"]={k:donors.get(v,v) for k,v in spec["slotAssets"].items()}
            rows[name]["fbx"]=str(mesh)
    assert set(rows)=={"part_02484","part_02487","part_02488","SM_K01_ForwardShell829",
                       "part_02190","part_02201","part_02218","part_02229"}
    key=hashlib.sha256(json.dumps([rows,coatings,game.digest(HERE/"native.py")],sort_keys=True).encode()).hexdigest()[:12]
    dest=OUT/"assets"/key
    dest.mkdir(parents=True,exist_ok=True)
    game.write(dest/"parts.json",rows)
    game.write(dest/"coatings.json",coatings)
    if (dest/"bundle/files.json").is_file():
        assert game.read(dest/"import.json")==game.read(dest/"reopen.json")
        return dest
    mats={v for row in rows.values() for v in row["slotAssets"].values()}
    for m in mats:
        if m.startswith(FOLDER): assert m in palette,m
    mats-=palette
    mats.add("/Game/Wayfarer/Materials/M_Industrial")
    mats.update(donors)
    deps=exterior.dependencies({m:m for m in mats})
    for m in mats:assert exterior.relative(m) in deps,m
    private=game.host/"Content/K01ShellMatch830"
    assert not private.exists(),"unowned or concurrent private host assets"
    exterior.observe_stop_request()
    game.guard.idle(game.host)
    exterior.OUT=dest
    with exterior.stage(deps):
        try:
            for phase in ("import","reopen"):
                args=[str(game.engine/"UnrealEditor-Cmd.exe"),game.project,"-run=pythonscript","-script="+str(HERE/"native.py"),*game.guard.FLAGS]
                env=dict(os.environ,WF_K01_MATCH830=str(dest),WF_EXTERIOR_PHASE=phase,WF_EXTERIOR_LAB=str(LAB),WAYFARER_COMMANDLET="1")
                with exterior.reserve("texture"):
                    game.run_tool(args,game.host,phase,dest,env)
                assert (dest/(phase+".json")).is_file(),dest/(phase+".log")
            assert game.read(dest/"import.json")==game.read(dest/"reopen.json")
            assets=[FOLDER+"/Meshes/"+name for name in rows]+sorted(palette)
            assets += [FOLDER+"/Textures/T_K01_"+key+"_BC" for key in coatings["atlases"]]
            game.write(dest/"asset.json",dict(asset=assets[0],cookSinglePackageNoRefs=True))
            game.bundle(dest,Path(assets[0][6:]),"K01Match830_"+key,assets_only=True,extra_assets=assets[1:],container_name="zzzzK01Match830_P")
        finally:
            if private.exists():
                hold=dest/"native"
                if hold.exists():hold=dest/("native-"+str(os.getpid()))
                assert private.resolve()==(game.host/"Content/K01ShellMatch830").resolve() and not hold.exists()
                private.rename(hold)
    return dest


if __name__=="__main__":
    if exe:=shutil.which("pwsh.exe"):os.environ.setdefault("WF_AUDIT_POWERSHELL",exe)
    use_host_shell()
    OUT.mkdir(exist_ok=True)
    with background_scope(OUT,task="K01 isolated shell import / reopen / cook"):
        dest=stage()
        print(dest,flush=True)
        if "--finish" in sys.argv[1:]:
            from client import shoot,playable
            shoot("after",dest)
            shoot("after",dest,height=720)
            playable(dest)
