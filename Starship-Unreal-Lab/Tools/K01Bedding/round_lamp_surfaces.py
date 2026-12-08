"""Build private copies of the four finishes on the isolated K-01 reading lamp."""
from contextlib import ExitStack
import json
import os
from pathlib import Path
import runpy
import shutil

PRIVATE = "/Game/Wayfarer/K01BerthLampReference/"
SHARED = "/Game/Wayfarer/Materials/Instances/"
COATS = {
    "Graphite": ("mat_0000", (.045,.043,.039), (0.,0.,0.), {"Family":0, "Metallic":.02, "Roughness":.78, "Variation":.08, "Stain":0., "Broad":.025}),
    "WarmRecess": ("mat_0002", (.285,.237,.175), (0.,0.,0.), {"Family":1, "Metallic":.60, "Roughness":.53}),
    "Opal": ("mat_0022", (.55,.44,.30), (.23,.115,.045), {"Metallic":0, "Roughness":.67}),
    "SatinRim": ("mat_0002", (.47,.41,.33), (0.,0.,0.), {"Family":1, "Metallic":.75, "Roughness":.46}),
}
PARTS = {"part_00158":{"mat_0000":"Graphite","mat_0002":"WarmRecess"},
         "part_00159":{"mat_0022":"Opal"}, "part_01314":{"mat_0002":"SatinRim"}}


def instance(role):
    return PRIVATE+"MI_K01_Lamp_"+role


def commandlet():
    import unreal as u
    lab=Path(os.environ["WF_DECK_LAB"])
    out=Path(os.environ["WF_VISUAL_STUDY_DIR"])
    phase=os.environ["WF_DECK_PHASE"]
    assert phase in ("import","reopen") and Path(u.Paths.project_dir()).resolve()==lab/"Automation/Work/Release382Assets"
    assert out.is_relative_to(lab/"Automation/Evidence") and "-nullrhi" in u.SystemLibrary.get_command_line().lower()
    lib,edit=u.EditorAssetLibrary,u.MaterialEditingLibrary
    report={}
    for role,(slot,tint,emission,scalars) in COATS.items():
        path=instance(role)
        original=lib.load_asset(SHARED+"MI_"+slot)
        assert original,slot
        if phase=="import":
            assert not lib.does_asset_exist(path)
            mi=lib.duplicate_asset(SHARED+"MI_"+slot,path)
            assert mi and mi.parent==original.parent
            for param,value in (("Tint",tint),("Emission",emission)):
                edit.set_material_instance_vector_parameter_value(mi,param,u.LinearColor(*value,1.0))
            for param,value in scalars.items():
                edit.set_material_instance_scalar_parameter_value(mi,param,float(value))
            edit.update_material_instance(mi)
            assert lib.save_loaded_asset(mi,False)
        mi=lib.load_asset(path)
        assert mi and mi.parent==original.parent and mi!=original
        entry={"parent":mi.parent.get_path_name(),"source":original.get_path_name(),"vectors":{},"scalars":{}}
        for param,want in (("Tint",tint),("Emission",emission)):
            c=edit.get_material_instance_vector_parameter_value(mi,param)
            actual=(c.r,c.g,c.b)
            assert max(abs(a-b) for a,b in zip(actual,want))<1e-5,(role,param,actual,want)
            entry["vectors"][param]=actual
        for param,want in scalars.items():
            actual=edit.get_material_instance_scalar_parameter_value(mi,param)
            assert abs(actual-want)<1e-5,(role,param,actual,want)
            entry["scalars"][param]=actual
        report[role]=entry
    runpy.run_path(str(lab/"Tools/CargoDeck753/native.py"),run_name="__main__")
    (out/("materials-"+phase+".json")).write_text(json.dumps(report,indent=2),encoding="utf-8")


def stage(out):
    from service_wall_client import LAB,game,exterior
    spec=game.read(out/"geometry.json")["assets"]
    assert set(PARTS)==set(spec)
    meshes=[]
    bindings={}
    for part,row in spec.items():
        assert row["bindings"]=={s:instance(r) for s,r in PARTS[part].items()},(part,row.get("bindings"))
        meshes.append(row["asset"])
        bindings.update({s:SHARED+"MI_"+s for s in row["slots"]})
    targets=meshes+[instance(r) for r in COATS]
    inputs={f.name:game.digest(f) for f in [Path(__file__),out/"geometry.json",LAB/"Tools/CargoDeck753/native.py",*(out/"fbx").glob("*.fbx")]}
    if (out/"bundle/files.json").exists():
        assert game.read(out/"surface-inputs.json")==inputs
        return
    exterior.OUT=out
    exterior.observe_stop_request()
    game.guard.idle(game.host)
    originals=exterior.dependencies(dict(enumerate(meshes))|bindings)
    assert all(exterior.relative(p) in originals for p in meshes+list(bindings.values()))
    with ExitStack() as stack:
        stack.enter_context(exterior.stage(originals))
        for role in COATS:
            rel=exterior.relative(instance(role))
            host_asset=game.host/rel
            assert host_asset.resolve().is_relative_to((game.host/"Content").resolve())
            assert not (LAB/rel).exists() and not host_asset.exists()
            host_asset.parent.mkdir(parents=True,exist_ok=True)
            stack.callback(host_asset.unlink,missing_ok=True)
        marker=out/"native-ready.json"
        if marker.exists():
            assert game.read(out/"surface-inputs.json")==inputs
            for rel,sha in game.read(marker).items():
                native=out/"native"/rel
                assert game.digest(native)==sha
                shutil.copy2(native,game.host/rel)
        else:
            for phase in ("import","reopen"):
                args=[str(game.engine/"UnrealEditor-Cmd.exe"),game.project,"-run=pythonscript","-script="+str(Path(__file__)),*game.guard.FLAGS]
                env=dict(os.environ,WF_DECK_LAB=str(LAB),WF_VISUAL_STUDY_DIR=str(out),WF_DECK_PHASE=phase,WAYFARER_COMMANDLET="1",PYTHONDONTWRITEBYTECODE="1")
                n=1
                while (out/f"surface-{phase}-{n}.log").exists():
                    n+=1
                with exterior.reserve("texture"):
                    game.run_tool(args,game.host,f"surface-{phase}-{n}",out,env)
            mesh_info=game.read(out/"native-reopen.json")
            assert mesh_info==game.read(out/"native-import.json")
            assert game.read(out/"materials-import.json")==game.read(out/"materials-reopen.json")
            for part,row in spec.items():
                assert dict(mesh_info[part]["materials"])==row["bindings"]
            ready={}
            for path in targets:
                rel=exterior.relative(path)
                dest=out/"native"/rel
                dest.parent.mkdir(parents=True,exist_ok=True)
                shutil.copy2(game.host/rel,dest)
                ready[rel.as_posix()]=game.digest(dest)
            game.write(out/"surface-inputs.json",inputs)
            game.write(marker,ready)
        game.write(out/"asset.json",{"asset":meshes[0],"cookSinglePackageNoRefs":True})
        game.bundle(out,Path(meshes[0][6:]),"K01LampRefCook",assets_only=True,extra_assets=targets[1:],
                    container_name="z"*36+"K01LampReference_798_P")


if __name__=="__main__":
    commandlet()
