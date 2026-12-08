"""Inspect the uninterrupted textile panel on the last verified, unmarked berth."""
from contextlib import ExitStack
import json
import os
from pathlib import Path
import runpy
import shutil
import sys

LAB = Path(__file__).resolve().parents[2]
STUDY = LAB / "Automation/Evidence/K01BeddingStudy"
OUT = STUDY / "berth-header-fabric-continuous"
PREVIOUS = STUDY / "berth-header-plain-a"
WEAVE = STUDY / "bedside-wall-b-weave-r2"
FOLDER = "/Game/Wayfarer/K01BerthHeaderFabric"
MAT = FOLDER + "/M_K01_BerthFasciaTextile"
BC = FOLDER + "/T_K01_BerthFasciaWeave_BC"
ORIGINAL = "/Game/Wayfarer/BunkWall783/"
OLD_MAT = ORIGINAL + "M_K01_WovenBolster"
OLD_BC = ORIGINAL + "T_K01_WovenBolster_BC"
NORMAL = ORIGINAL + "T_K01_WovenBolster_N"
SWATCH = OUT / "textures/T_K01_BerthFasciaWeave_BC.png"


def swatch():
    from PIL import Image
    import numpy as np
    from service_wall_client import game
    source = WEAVE / "textures/T_K01_WovenBolster_BC.png"
    assert game.digest(source) == game.read(WEAVE / "imported-inputs.json")[source.stem]
    base = np.asarray(Image.open(source).convert("RGB"), dtype=float)
    fine = base.mean(axis=2)
    y, x = (np.indices(fine.shape, dtype=float) + .5) / fine.shape[0]
    rng = np.random.default_rng(803)
    tau = 2*np.pi
    def yarn(across, along, ends, slubs):
        phase = ends*across + .09*np.sin(tau*(3*along + across))
        spindle = np.floor(phase).astype(int) % ends
        fleece = rng.normal(size=(ends, slubs))
        offset = slubs*along + .3*np.sin(tau*across)
        index = np.floor(offset).astype(int)
        t = offset - index
        t = t*t*(3.-2.*t)
        dye = (1.-t)*fleece[spindle, index % slubs] + t*fleece[spindle, (index+1) % slubs]
        return dye*(.45+.55*np.sin(np.pi*phase)**2), spindle
    warp, row = yarn(x, y, 81, 49)
    weft, col = yarn(y, x, 89, 53)
    pick = np.where((row-col)%4 < 2, .66, .34)
    thread = pick*warp + (1.-pick)*weft
    # Keep visible yarn flecks; suppress the low-frequency clouds from adjoining slubs.
    f = np.fft.fftfreq(thread.shape[0])
    smooth = np.exp(-2*np.pi**2*10.**2 * (f[None,:]**2+f[:,None]**2))
    thread -= .92*np.fft.ifft2(np.fft.fft2(thread)*smooth).real
    thread = (thread-thread.mean())/thread.std()
    dye = np.array([126.,125.,109.]) + (fine-fine.mean())[:,:,None]*1.5 + thread[:,:,None]*9.
    SWATCH.parent.mkdir(exist_ok=True, parents=True)
    Image.fromarray(np.rint(np.clip(dye,0,255)).astype("uint8")).save(SWATCH)


def editor():
    import unreal as ue
    assert Path(ue.Paths.project_dir()).resolve() == LAB / "Automation/Work/Release382Assets"
    assert "-nullrhi" in ue.SystemLibrary.get_command_line().lower()
    phase = os.environ["WF_DECK_PHASE"]
    lib, edit, prop = ue.EditorAssetLibrary, ue.MaterialEditingLibrary, ue.MaterialProperty
    color_only = os.environ.get("WF_FABRIC_COLOR_ONLY") == "1"
    if phase == "import":
        assert not lib.does_asset_exist(BC) and lib.does_asset_exist(MAT) == color_only
        task = ue.AssetImportTask()
        task.filename, task.destination_path = str(SWATCH), FOLDER
        task.destination_name, task.automated = SWATCH.stem, True
        ue.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
        assert len(task.imported_object_paths) == 1
        texture = lib.load_asset(BC)
        texture.set_editor_property("srgb", True)
        texture.set_editor_property("compression_no_alpha", True)
        assert lib.save_loaded_asset(texture, False)
        if not color_only:
            material = lib.duplicate_asset(OLD_MAT, MAT)
            sample = edit.get_material_property_input_node(material, prop.MP_BASE_COLOR)
            assert sample.get_editor_property("texture") == lib.load_asset(OLD_BC)
            sample.set_editor_property("texture",texture)
            edit.recompile_material(material)
            assert lib.save_loaded_asset(material, False)
    material, texture = lib.load_asset(MAT), lib.load_asset(BC)
    assert texture.srgb and texture.blueprint_get_size_x() == texture.blueprint_get_size_y() == 1024
    assert texture.address_x == texture.address_y == ue.TextureAddress.TA_WRAP
    assert edit.get_material_property_input_node(material, prop.MP_BASE_COLOR).get_editor_property("texture") == texture
    normal = edit.get_material_property_input_node(material, prop.MP_NORMAL)
    assert normal.get_editor_property("texture") == lib.load_asset(NORMAL)
    assert normal.get_editor_property("sampler_type") == ue.MaterialSamplerType.SAMPLERTYPE_NORMAL
    assert abs(edit.get_material_property_input_node(material, prop.MP_ROUGHNESS).get_editor_property("r")-.88)<1e-5
    assert edit.get_material_property_input_node(material, prop.MP_EMISSIVE_COLOR) is None
    if not color_only:
        runpy.run_path(str(LAB/"Tools/CargoDeck753/native.py"),run_name="__main__")
    geom = json.loads((OUT / "geometry.json").read_bytes())["assets"]["part_00009"]
    cloth = lib.load_asset(geom["asset"])
    assigned = {str(s.material_slot_name):s.material_interface.get_path_name().split(".")[0] for s in cloth.static_materials}
    assert assigned == {"mat_0002":MAT}
    receipt = dict(assigned=assigned, normal=NORMAL, weave=BC, roughness=.88, srgb=True, size=[1024,1024])
    (OUT / f"fabric-{phase}.json").write_text(json.dumps(receipt,indent=2),encoding="utf8")


def stage():
    from service_wall_client import exterior, game
    spec = game.read(OUT / "geometry.json")["assets"]
    assert set(spec) == {"part_00004","part_00009"}
    assert spec["part_00009"]["bindings"] == {"mat_0002": MAT}
    meshes = [r["asset"] for r in spec.values()]
    names = meshes + [MAT,BC]
    private = {OLD_MAT: STUDY/"bedside-wall-b", OLD_BC: WEAVE, NORMAL:WEAVE}
    inputs = {p.name:game.digest(p) for p in [SWATCH, OUT/"geometry.json", *(OUT/"fbx").glob("*.fbx")]}
    for name, src in private.items():
        rel = exterior.relative(name)
        inputs[name] = game.digest(src/"native"/rel)
        assert inputs[name] == game.read(src/"native-ready.json")[rel.as_posix()]
    if (OUT/"bundle/files.json").exists():
        assert game.read(OUT/"input-hashes.json")==inputs
        return
    dependencies = [r.get("bindings",{}).get(s, "/Game/Wayfarer/Materials/Instances/MI_"+s)
                    for r in spec.values() for s in r["slots"]]
    originals = exterior.dependencies(dict(enumerate(meshes+dependencies)))
    assert all(exterior.relative(n) in originals for n in meshes)
    exterior.OUT = OUT
    exterior.observe_stop_request()
    game.guard.idle(game.host)
    with ExitStack() as stack:
        stack.enter_context(exterior.stage(originals))
        for n in [MAT, BC, *private]:
            rel = exterior.relative(n)
            dest = game.host/rel
            assert not dest.exists() and not (LAB/rel).exists(), dest
            dest.parent.mkdir(parents=True,exist_ok=True)
            stack.callback(dest.unlink,missing_ok=True)
            if n in private:
                shutil.copy2(private[n]/"native"/rel,dest)
        receipt = OUT/"native-ready.json"
        if not receipt.exists():
            initial = OUT/"first-weave"
            color_only = (initial/"native-ready.json").is_file()
            if color_only:
                previous = game.read(initial/"input-hashes.json")
                assert all(previous[name]==sha for name,sha in inputs.items() if name != SWATCH.name)
                for name in [*meshes,MAT]:
                    rel = exterior.relative(name)
                    assert game.digest(initial/"native"/rel)==game.read(initial/"native-ready.json")[rel.as_posix()]
                    shutil.copy2(initial/"native"/rel,game.host/rel)
            for phase in ("import","reopen"):
                n = 1
                while (OUT/f"{phase}-{n}.log").exists():
                    n += 1
                args=[str(game.engine/"UnrealEditor-Cmd.exe"),game.project,"-run=pythonscript","-script="+str(Path(__file__)),*game.guard.FLAGS]
                env=dict(os.environ,WF_DECK_LAB=str(LAB),WF_VISUAL_STUDY_DIR=str(OUT),WF_DECK_PHASE=phase,
                         WAYFARER_COMMANDLET="1",PYTHONDONTWRITEBYTECODE="1",WF_FABRIC_COLOR_ONLY="1" if color_only else "0")
                with exterior.reserve("texture"):
                    game.run_tool(args,game.host,f"{phase}-{n}",OUT,env)
            for label in ("native","fabric"):
                assert game.read(OUT/f"{label}-import.json")==game.read(OUT/f"{label}-reopen.json")
            assert game.digest(OUT/"geometry.json")==inputs["geometry.json"]
            assert all(game.digest(p)==inputs[p.name] for p in (OUT/"fbx").glob("*.fbx"))
            pin={}
            for n in names:
                rel=exterior.relative(n)
                dest=OUT/"native"/rel
                dest.parent.mkdir(parents=True,exist_ok=True)
                shutil.copy2(game.host/rel,dest)
                pin[rel.as_posix()]=game.digest(dest)
            game.write(OUT/"input-hashes.json",inputs)
            game.write(receipt,pin)
        else:
            assert game.read(OUT/"input-hashes.json")==inputs
            for rel, sha in game.read(receipt).items():
                assert game.digest(OUT/"native"/rel)==sha
                shutil.copy2(OUT/"native"/rel,game.host/rel)
        game.write(OUT/"asset.json",dict(asset=meshes[0],cookSinglePackageNoRefs=True))
        game.bundle(OUT,Path(meshes[0][6:]),"K01BerthTextile803Cook-"+inputs[SWATCH.name][:8],assets_only=True,extra_assets=names[1:],
                    container_name="z"*43+"K01BerthContinuousTextile_803_P")


def mount():
    from service_wall_client import game
    import berth_fold_a_client as folded
    folded.OUT=OUT
    obsolete={Path(r["asset"]).name for r in game.read(OUT/"geometry.json")["assets"].values()}
    source=PREVIOUS/"bundle"
    held=folded.repack(source,obsolete,"unmarked")
    previous=PREVIOUS/"mounted"
    old=game.read(source/"files.json")
    active=game.read(previous/"files.json")
    assert all(active[n]==s for n,s in old.items())
    dest=OUT/"mounted"
    dest.mkdir(exist_ok=True)
    result={}
    for folder,skip in [(previous,old),(held,{}),(OUT/"bundle",{})]:
        for name,sha in game.read(folder/"files.json").items():
            if name in skip:
                continue
            assert name not in result and game.digest(folder/name)==sha
            if not (dest/name).exists(): os.link(folder/name,dest/name)
            assert game.digest(dest/name)==sha
            result[name]=sha
    game.write(dest/"files.json",result)


def main():
    import berth_header_client as capture
    from service_wall_b3_client import background_scope
    from galley_upper_client import use_host_shell
    from service_wall_client import game
    use_host_shell()
    OUT.mkdir(exist_ok=True,parents=True)
    swatch()
    if len(sys.argv)>1 and sys.argv[1]=="swatch":
        return
    with background_scope(OUT,task="K01 continuous woven fascia"):
        stage()
        mount()
        capture.OUT=OUT
        captures={}
        for h,upper in [(720,True),(720,False),(1080,False)]:
            key=("upper-" if upper else "berth-")+str(h)
            captures[key]=capture.photo(h,upper,PREVIOUS/"shipping")
            print(key,captures[key]["images"],flush=True)
        game.write(OUT/"paired.json",dict(captures=captures,desktopInstalled=False,rollback=str(PREVIOUS/"mounted")))


if __name__=="__main__":
    if os.environ.get("WF_DECK_PHASE"): editor()
    else: main()
