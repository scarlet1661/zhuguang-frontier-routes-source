"""Calibrate only the private opal window on the assembled K-01 bedside light."""
from contextlib import ExitStack
import json
import os
from pathlib import Path
import shutil

FOLDER = "/Game/Wayfarer/K01BerthLampReference/"
MATERIAL = FOLDER + "M_K01_Lamp_OpalDiffuser"
INSTANCE = FOLDER + "MI_K01_Lamp_Opal"
STOCK = "/Game/Wayfarer/Materials/Instances/MI_mat_0022"
# Coordinates are centimetres in the imported lens mesh, verified by the reopened bounds.
# The original material's base colour, roughness and shading stay in use for reflected light.
DIFFUSION = """
float2 delta=P.xz-float2(13.628524,-4.112073);
float2 unit=float2(dot(delta,float2(.95105652,.30901699))/4.40336,
                   dot(delta,float2(-.30901699,.95105652))/1.40452);
float edge=smoothstep(.12,1.0,length(unit));
return lerp(Centre, Edge, edge);
"""
CENTRE = (.95, .52, .21)
EDGE = (.43, .205, .085)


def commandlet():
    import unreal as u
    lab = Path(os.environ["WF_DECK_LAB"])
    out = Path(os.environ["WF_VISUAL_STUDY_DIR"])
    phase = os.environ["WF_DECK_PHASE"]
    assert Path(u.Paths.project_dir()).resolve() == lab/"Automation/Work/Release382Assets"
    assert out.is_relative_to(lab/"Automation/Evidence") and phase in ("import","reopen")
    lib,edit = u.EditorAssetLibrary, u.MaterialEditingLibrary
    prop = u.MaterialProperty.MP_EMISSIVE_COLOR
    stock, mi = lib.load_asset(STOCK), lib.load_asset(INSTANCE)
    assert stock and mi and stock!=mi
    if phase=="import":
        assert mi.parent==stock.parent and not lib.does_asset_exist(MATERIAL)
        mat = lib.duplicate_asset(stock.parent.get_path_name().split(".")[0], MATERIAL)
        def expr(cls, **args):
            e = edit.create_material_expression(mat, cls)
            for k,v in args.items():
                e.set_editor_property(k,v)
            return e
        ps = u.MaterialPositionTransformSource
        local = expr(u.MaterialExpressionTransformPosition,transform_source_type=ps.TRANSFORMPOSSOURCE_WORLD,
                     transform_type=ps.TRANSFORMPOSSOURCE_LOCAL)
        assert edit.connect_material_expressions(expr(u.MaterialExpressionWorldPosition),"",local,"")
        shade = expr(u.MaterialExpressionCustom,description="Warm diffuser from centre to rolled edge",code=DIFFUSION,
                     output_type=u.CustomMaterialOutputType.CMOT_FLOAT3)
        entries = []
        for name in ("P","Centre","Edge"):
            i = u.CustomInput()
            i.set_editor_property("input_name",name)
            entries.append(i)
        shade.set_editor_property("inputs",entries)
        for name,source in [
            ("P",local),
            ("Centre",expr(u.MaterialExpressionConstant3Vector,constant=u.LinearColor(*CENTRE,1))),
            ("Edge",expr(u.MaterialExpressionConstant3Vector,constant=u.LinearColor(*EDGE,1))),
        ]:
            assert edit.connect_material_expressions(source,"",shade,name)
        assert edit.connect_material_property(shade,"",prop)
        edit.recompile_material(mat)
        assert lib.save_loaded_asset(mat,False)
        edit.set_material_instance_parent(mi,mat)
        edit.update_material_instance(mi)
        assert lib.save_loaded_asset(mi,False)
    master=lib.load_asset(MATERIAL)
    assert mi.parent==master and stock.parent!=master
    node=edit.get_material_property_input_node(master,prop)
    assert isinstance(node,u.MaterialExpressionCustom) and node.get_editor_property("code")==DIFFUSION
    sources=edit.get_inputs_for_material_expression(master,node)
    assert isinstance(sources[0],u.MaterialExpressionTransformPosition)
    params={}
    for k,src,want in zip(("centre","edge"), sources[1:], (CENTRE,EDGE),strict=True):
        c=src.get_editor_property("constant")
        actual=(c.r,c.g,c.b)
        assert max(abs(a-b) for a,b in zip(want,actual))<1.e-5
        params[k]=actual
    for attribute in (u.MaterialProperty.MP_BASE_COLOR,u.MaterialProperty.MP_ROUGHNESS):
        assert edit.get_material_property_input_node(master,attribute).get_name()==edit.get_material_property_input_node(stock.parent,attribute).get_name()
    (out/("opal-"+phase+".json")).write_text(json.dumps(dict(instance=INSTANCE,master=MATERIAL,
        emission=params,profile=DIFFUSION,original=stock.get_path_name()), indent=2), encoding="utf-8")


def stage(reference):
    from service_wall_client import LAB,exterior,game
    out=reference/"opal-calibrated"
    out.mkdir(exist_ok=True)
    script=Path(__file__)
    inputs={script.name:game.digest(script),"sourceInstance":game.read(reference/"native-ready.json")[exterior.relative(INSTANCE).as_posix()]}
    if (out/"bundle/files.json").exists():
        assert game.read(out/"inputs.json")==inputs
        return
    exterior.OUT=out
    game.guard.idle(game.host)
    rel,master_rel=map(exterior.relative,(INSTANCE,MATERIAL))
    with ExitStack() as stack:
        stack.enter_context(exterior.stage(exterior.dependencies({"opal":STOCK})))
        for p in (rel,master_rel):
            target=game.host/p
            assert target.resolve().is_relative_to((game.host/"Content").resolve())
            assert not target.exists() and not (LAB/p).exists()
            target.parent.mkdir(parents=True,exist_ok=True)
            stack.callback(target.unlink,missing_ok=True)
        if (out/"native-ready.json").exists():
            assert inputs==game.read(out/"inputs.json")
            for p,h in game.read(out/"native-ready.json").items():
                assert game.digest(out/"native"/p)==h
                shutil.copy2(out/"native"/p,game.host/p)
        else:
            source=reference/"native"/rel
            assert game.digest(source)==inputs["sourceInstance"]
            shutil.copy2(source,game.host/rel)
            for phase in ("import","reopen"):
                idx=1
                while (out/f"opal-{phase}-{idx}.log").exists(): idx+=1
                args=[str(game.engine/"UnrealEditor-Cmd.exe"),game.project,"-run=pythonscript","-script="+str(script),*game.guard.FLAGS]
                env=dict(os.environ,WF_DECK_LAB=str(LAB),WF_VISUAL_STUDY_DIR=str(out),WF_DECK_PHASE=phase,
                         WAYFARER_COMMANDLET="1",PYTHONDONTWRITEBYTECODE="1")
                with exterior.reserve("texture"):
                    game.run_tool(args,game.host,f"opal-{phase}-{idx}",out,env)
            assert game.read(out/"opal-import.json")==game.read(out/"opal-reopen.json")
            pins={}
            for p in (rel,master_rel):
                dest=out/"native"/p
                dest.parent.mkdir(parents=True,exist_ok=True)
                shutil.copy2(game.host/p,dest)
                pins[p.as_posix()]=game.digest(dest)
            game.write(out/"inputs.json",inputs)
            game.write(out/"native-ready.json",pins)
        game.write(out/"asset.json",dict(asset=INSTANCE,cookSinglePackageNoRefs=True))
        game.bundle(out,Path(INSTANCE[6:]),"K01RefLampOpalCook",assets_only=True,extra_assets=[MATERIAL],
                    container_name="z"*37+"K01RefLampOpal_798_P")


if __name__=="__main__":
    commandlet()
