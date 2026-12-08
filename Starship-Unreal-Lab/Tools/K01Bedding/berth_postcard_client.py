"""Mount the berth postcard over the isolated, matched C reading-lamp Shipping cabin."""
from contextlib import ExitStack
import json
import os
from pathlib import Path
import runpy
import shutil
import sys

FOLDER = "/Game/Wayfarer/K01BerthPostcard"
PAPER = FOLDER + "/M_K01_KeepsakePaper"
TEXTURE = FOLDER + "/T_K01_HomePort07_BC"
LEGEND = "/Game/Wayfarer/Runtime/FreightArt132/Signs/SIGN_Home"
MASK = "/Game/Wayfarer/K01GalleyUpperA/M_GalleyDoorRetired"
OPTICS = "berth-reading-lamp-c/reference-fit/opal-calibrated"


def commandlet():
    import unreal as u
    lab = Path(os.environ["WF_DECK_LAB"])
    out = Path(os.environ["WF_VISUAL_STUDY_DIR"])
    phase = os.environ["WF_DECK_PHASE"]
    assert Path(u.Paths.project_dir()).resolve() == lab/"Automation/Work/Release382Assets"
    assert "-nullrhi" in u.SystemLibrary.get_command_line().lower()
    assert phase in ("import", "reopen")
    lib, edit, p = u.EditorAssetLibrary, u.MaterialEditingLibrary, u.MaterialProperty
    save = lambda obj: lib.save_loaded_asset(obj, False)
    scalars = [(p.MP_ROUGHNESS,.80), (p.MP_METALLIC,0.), (p.MP_SPECULAR,.25)]
    if phase == "import":
        assert not lib.does_asset_exist(TEXTURE) and not lib.does_asset_exist(PAPER)
        task = u.AssetImportTask()
        task.filename = str(out/(TEXTURE.rsplit("/",1)[1]+".png"))
        task.destination_path, task.automated = FOLDER, True
        u.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
        assert len(task.imported_object_paths) == 1
        tex = lib.load_asset(TEXTURE)
        tex.set_editor_property("srgb",True)
        tex.set_editor_property("compression_no_alpha",True)
        tex.set_editor_property("address_x",u.TextureAddress.TA_CLAMP)
        tex.set_editor_property("address_y",u.TextureAddress.TA_CLAMP)
        assert save(tex)
        mat = u.AssetToolsHelpers.get_asset_tools().create_asset(PAPER.rsplit("/",1)[1], FOLDER, u.Material, u.MaterialFactoryNew())
        sample = edit.create_material_expression(mat, u.MaterialExpressionTextureSample)
        sample.set_editor_property("texture",tex)
        assert edit.connect_material_property(sample,"RGB",p.MP_BASE_COLOR)
        for prop,value in scalars:
            c = edit.create_material_expression(mat,u.MaterialExpressionConstant)
            c.set_editor_property("r",value)
            assert edit.connect_material_property(c,"",prop)
        edit.recompile_material(mat)
        assert save(mat)
    mat, tex = lib.load_asset(PAPER), lib.load_asset(TEXTURE)
    assert mat and tex and tex.srgb and tex.blueprint_get_size_x()==tex.blueprint_get_size_y()==512
    assert u.TextureMipGenSettings.TMGS_NO_MIPMAPS != tex.get_editor_property("mip_gen_settings")
    assert tex.address_x == tex.address_y == u.TextureAddress.TA_CLAMP
    assert edit.get_material_property_input_node(mat,p.MP_BASE_COLOR).get_editor_property("texture") == tex
    assert edit.get_material_property_input_node(mat,p.MP_EMISSIVE_COLOR) is None
    for prop,value in scalars:
        assert abs(edit.get_material_property_input_node(mat,prop).get_editor_property("r")-value)<1e-5
    mask, sign = lib.load_asset(MASK), lib.load_asset(LEGEND)
    assert mask and mask.blend_mode==u.BlendMode.BLEND_MASKED and sign
    assert edit.get_material_property_input_node(mask,p.MP_OPACITY_MASK).get_editor_property("r")==0
    if phase=="import":
        for i in range(len(sign.static_materials)):
            sign.set_material(i,mask)
        assert save(sign)
    assert all(sign.get_material(i)==mask for i in range(len(sign.static_materials)))
    runpy.run_path(str(lab/"Tools/CargoDeck753/native.py"),run_name="__main__")
    (out/("postcard-"+phase+".json")).write_text(json.dumps(dict(srgb=tex.srgb, dimensions=[512,512],
        texture=TEXTURE, boundPaper=PAPER, metallic=0,roughness=.8,specular=.25,emissive=False,
        mipMode=str(tex.get_editor_property("mip_gen_settings")),maskedSign=LEGEND,signSlots=len(sign.static_materials)),
        indent=2),encoding="utf-8")


def stage(out):
    from service_wall_client import LAB, STUDY, exterior, game
    spec=game.read(out/"geometry.json")["assets"]
    meshpaths=[r["asset"] for r in spec.values()]
    assert set(spec)=={"part_00156","part_00157"} and spec["part_00157"]["bindings"]=={"mat_0021":PAPER}
    names=meshpaths+[LEGEND,PAPER,TEXTURE]
    inputs={f.name:game.digest(f) for f in [Path(__file__), LAB/"Tools/CargoDeck753/native.py",out/"geometry.json",
                                          out/"T_K01_HomePort07_BC.png",*(out/"fbx").glob("*.fbx")]}
    assert inputs["T_K01_HomePort07_BC.png"]==game.read(out/"print-source.json")["textureSha256"]
    base=STUDY/"galley-upper-locker-a"
    maskpath=exterior.relative(MASK)
    maskfile=base/"native"/maskpath
    inputs["existingHiddenMaterial"]=game.digest(maskfile)
    assert inputs["existingHiddenMaterial"]==game.read(base/"native-ready.json")[maskpath.as_posix()]
    if (out/"bundle/files.json").exists():
        assert game.read(out/"input-hashes.json")==inputs
        return
    exterior.OUT=out
    exterior.observe_stop_request()
    game.guard.idle(game.host)
    originals=exterior.dependencies(dict(enumerate(meshpaths+[LEGEND])))
    assert all(exterior.relative(p) in originals for p in meshpaths+[LEGEND])
    with ExitStack() as stack:
        stack.enter_context(exterior.stage(originals))
        for name in [PAPER,TEXTURE,MASK]:
            rel=exterior.relative(name)
            target=game.host/rel
            assert not (LAB/rel).exists() and not target.exists()
            target.parent.mkdir(parents=True,exist_ok=True)
            stack.callback(target.unlink,missing_ok=True)
        shutil.copy2(maskfile,game.host/maskpath)
        ready=out/"native-ready.json"
        if ready.exists():
            assert game.read(out/"input-hashes.json")==inputs
            for rel,sha in game.read(ready).items():
                f=out/"native"/rel
                assert game.digest(f)==sha
                shutil.copy2(f,game.host/rel)
        else:
            for phase in ("import","reopen"):
                seq=1
                while (out/f"paper-{phase}-{seq}.log").exists():
                    seq+=1
                env=dict(os.environ,WF_DECK_LAB=str(LAB),WF_VISUAL_STUDY_DIR=str(out),
                         WF_DECK_PHASE=phase,WAYFARER_COMMANDLET="1",PYTHONDONTWRITEBYTECODE="1")
                args=[str(game.engine/"UnrealEditor-Cmd.exe"),game.project,"-run=pythonscript",
                      "-script="+str(Path(__file__)),*game.guard.FLAGS]
                with exterior.reserve("texture"):
                    game.run_tool(args,game.host,f"paper-{phase}-{seq}",out,env)
            for group in ("native","postcard"):
                assert game.read(out/(group+"-import.json"))==game.read(out/(group+"-reopen.json"))
            files={}
            for name in names:
                rel=exterior.relative(name)
                native=out/"native"/rel
                native.parent.mkdir(exist_ok=True,parents=True)
                shutil.copy2(game.host/rel,native)
                files[rel.as_posix()]=game.digest(native)
            game.write(out/"input-hashes.json",inputs)
            game.write(ready,files)
        game.write(out/"asset.json",dict(asset=names[0],cookSinglePackageNoRefs=True))
        game.bundle(out,Path(names[0][6:]),"K01BerthPostcardCook",assets_only=True,extra_assets=names[1:],
                    container_name="z"*38+"K01BerthPostcard_799_P")


def photo(out,height):
    from service_wall_client import STUDY, SEED, exterior, game
    from service_wall_b3_client import packet
    baseline=STUDY/OPTICS
    overlay=packet(baseline/"unique-mounted",out/"bundle",out/"mounted")
    prev=baseline/"shipping-unique/after"/str(height)
    ref=game.read(prev/"captures.json")
    obs=STUDY/"berth-reading-lamp-c/observer"
    build=game.read(obs/"build.json")
    binary=obs/build["binary"]
    assert build["hostRestored"] and game.digest(binary)==build["sha256"]==ref["clientSha256"]
    pins=dict(overlay=game.digest(overlay/"files.json"),seed=game.digest(SEED),base=game.digest(prev/"captures.json"))
    target=out/"shipping"/str(height)
    def check(metrics):
        assert metrics["passed"] and metrics["normalEntry"] and metrics["normalSessionUnchanged"]
        assert metrics["samples"]==ref["samples"]
    if not (target/"captures.json").exists():
        exterior.observe_stop_request()
        game.capture("Distribution725",binary=binary,folder=target,bundle_dir=overlay,height=height,
                     seed=SEED,base_version=786,fixed_step=True,expected_images=list(ref["images"]),distribution_check=check)
        game.write(target/"postcard-inputs.json",pins)
    assert game.read(target/"postcard-inputs.json")==pins
    result=game.read(target/"captures.json")
    assert result["samples"]==ref["samples"] and result["clientSha256"]==ref["clientSha256"]
    for name,sha in result["images"].items():
        assert game.digest(target/name)==sha!=ref["images"][name] and game.digest(prev/name)==ref["images"][name]
    safety=game.read(target/"client-safety.json")
    assert safety["windows"]==safety["exitCode"]==safety["endpoints"]==0
    return dict(before=str(prev),after=str(target),images=result["images"],client=result["clientSha256"])


def review():
    from service_wall_client import STUDY, game
    from service_wall_b3_client import background_scope
    from galley_upper_client import use_host_shell
    out=STUDY/"berth-postcard-c"
    use_host_shell()
    with background_scope(out,task="K01 isolated berth postcard"):
        stage(out)
        captures={}
        for height in (1080,720):
            captures[str(height)]=photo(out,height)
            print("Shipping",height,captures[str(height)]["images"],flush=True)
        game.write(out/"paired.json",dict(captures=captures,desktopInstalled=False,rollback=str(STUDY/OPTICS/"unique-mounted")))


if __name__=="__main__":
    if os.environ.get("WF_DECK_PHASE"):
        commandlet()
    else:
        review()

