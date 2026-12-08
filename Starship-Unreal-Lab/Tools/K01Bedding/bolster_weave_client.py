"""Import two texture replacements and show them on the photographed, unchanged B assembly."""
from contextlib import ExitStack
from pathlib import Path
import json
import os
import shutil
import sys


LAB = Path(os.environ["WF_DECK_LAB"]) if "WF_DECK_LAB" in os.environ else Path(__file__).resolve().parents[2]
BASE = LAB/"Automation/Evidence/K01BeddingStudy/bedside-wall-b"
OUT = BASE.parent/"bedside-wall-b-weave-r2"
FOLDER = "/Game/Wayfarer/BunkWall783"
TEXTURES = ["T_K01_WovenBolster_BC", "T_K01_WovenBolster_N"]
PATHS = [FOLDER+"/"+n for n in TEXTURES]


def import_textures(phase):
    import unreal as ue

    assert Path(ue.Paths.project_dir()).resolve() == (LAB/"Automation/Work/Release382Assets").resolve()
    assert "-nullrhi" in ue.SystemLibrary.get_command_line().lower()
    lib = ue.EditorAssetLibrary
    tools = ue.AssetToolsHelpers.get_asset_tools()
    record = {}
    for name, path in zip(TEXTURES,PATHS):
        old = lib.load_asset(path)
        assert old, path
        def settings(texture):
            return {k:str(texture.get_editor_property(k)) for k in
                    ("srgb","compression_settings","address_x","address_y","mip_gen_settings",
                     "lod_group","lod_bias","filter","flip_green_channel")}
        stock = settings(old)
        if phase == "import":
            task = ue.AssetImportTask()
            task.filename = str(OUT/"textures"/(name+".png"))
            task.destination_path = FOLDER
            task.destination_name = name
            task.automated = True
            task.replace_existing = True
            task.replace_existing_settings = False
            task.save = True
            tools.import_asset_tasks([task])
            assert list(task.imported_object_paths)==[path+"."+name], name
        texture = lib.load_asset(path)
        assert settings(texture)==stock, (name,stock,settings(texture))
        assert texture.srgb == name.endswith("_BC")
        assert texture.address_x == texture.address_y == ue.TextureAddress.TA_WRAP
        assert not texture.get_editor_property("flip_green_channel")
        source = Path(texture.get_editor_property("asset_import_data").get_first_filename()).resolve()
        assert source == (OUT/"textures"/(name+".png")).resolve(), (name,source)
        record[name] = stock
    (OUT/(phase+".json")).write_text(json.dumps(record,indent=2),encoding="utf-8")


def prepare():
    source_pngs = {n:game.digest(OUT/"textures"/(n+".png")) for n in TEXTURES}
    paths = [Path("Content")/(p[6:]+".uasset") for p in PATHS]
    previous = game.read(BASE/"native-ready.json")
    output = OUT/"bundle/files.json"
    if not output.is_file():
        observe_stop_request()
        game.guard.idle(game.host)
        game.guard.guard.require_no_authorization(game.guard.guard.processes(),OUT/"authorization.json",0)
        with ExitStack() as clean:
            for rel in paths:
                host_asset = game.host/rel
                assert host_asset.resolve().is_relative_to((game.host/"Content/Wayfarer/BunkWall783").resolve())
                assert not host_asset.exists() and not (LAB/rel).exists()
                original = BASE/"native"/rel
                assert game.digest(original) == previous[rel.as_posix()]
                host_asset.parent.mkdir(parents=True,exist_ok=True)
                shutil.copy2(original,host_asset)
                clean.callback(host_asset.unlink,missing_ok=True)
            for phase in ("import","reopen"):
                prefix = phase+"-1"
                i = 1
                while (OUT/(prefix+".log")).exists():
                    i+=1
                    prefix=phase+"-"+str(i)
                env = dict(os.environ, WF_DECK_LAB=str(LAB), WF_BOLSTER_WEAVE_EDITOR=phase,
                           WAYFARER_COMMANDLET="1",PYTHONDONTWRITEBYTECODE="1")
                args = [str(game.engine/"UnrealEditor-Cmd.exe"),game.project,"-run=pythonscript",
                        "-script="+str(Path(__file__).resolve()),*game.guard.FLAGS]
                with reserve("texture"):
                    game.run_tool(args,game.host,prefix,OUT,env)
                assert (OUT/(phase+".json")).is_file()
            assert game.read(OUT/"import.json")==game.read(OUT/"reopen.json")
            ready = {}
            for rel in paths:
                native = OUT/"native"/rel
                native.parent.mkdir(parents=True,exist_ok=True)
                shutil.copy2(game.host/rel,native)
                ready[rel.as_posix()] = game.digest(native)
                assert ready[rel.as_posix()] != previous[rel.as_posix()]
            game.write(OUT/"native-ready.json",ready)
            game.write(OUT/"asset.json",dict(asset=PATHS[0],cookSinglePackageNoRefs=True))
            game.write(OUT/"imported-inputs.json",source_pngs)
            game.bundle(OUT,Path(PATHS[0][6:]),"K01BunkWallWeaveFinishCook",assets_only=True,
                        extra_assets=PATHS[1:],container_name="zzzzzzzzzzzzzzzzzzzzzzK01WallBWeaveR2_784_P")
    assert game.read(OUT/"imported-inputs.json")==source_pngs
    # Keep the B geometry/material container byte-identical. The later patch owns two textures only.
    combined = OUT/"mounted-bundles"
    combined.mkdir(exist_ok=True)
    files = {}
    for bundle in (BASE/"bundle", OUT/"bundle"):
        for name,sha in game.read(bundle/"files.json").items():
            assert name not in files and game.digest(bundle/name)==sha
            dst = combined/name
            if not dst.is_file():
                shutil.copy2(bundle/name,dst)
            assert game.digest(dst)==sha
            files[name]=sha
    game.write(combined/"files.json",files)


def photograph(height):
    prior_dir = BASE/"shipping/after"/str(height)
    prior = game.read(prior_dir/"captures.json")
    observer = game.read(BASE/"observer/build.json")
    binary = BASE/"observer"/observer["binary"]
    assert game.digest(binary)==prior["clientSha256"]
    def same_geometry(metrics):
        assert metrics["normalEntry"] and metrics["normalSessionUnchanged"] and metrics["wallComparison"]
        assert metrics["samples"]==prior["samples"]
    target = OUT/"shipping"/str(height)
    if not (target/"captures.json").is_file():
        observe_stop_request()
        game.guard.guard.require_no_authorization(game.guard.guard.processes(),OUT/"camera-authorization.json",0)
        game.capture("Distribution725",binary=binary,folder=target,height=height,seed=SEED,base_version=782,
                     bundle_dir=OUT/"mounted-bundles",fixed_step=True,expected_images=NAMES,
                     distribution_check=same_geometry)
    new = game.read(target/"captures.json")
    assert new["clientSha256"]==prior["clientSha256"] and new["testOnly"] and not new["installed"]
    for name in NAMES:
        assert game.digest(prior_dir/name)==prior["images"][name]
        assert game.digest(target/name)==new["images"][name]!=prior["images"][name]
    print("Matched B textile photographs",height,flush=True)


if "WF_BOLSTER_WEAVE_EDITOR" in os.environ:
    import_textures(os.environ["WF_BOLSTER_WEAVE_EDITOR"])
elif __name__=="__main__":
    from wall_client import SEED,NAMES,game,observe_stop_request,reserve
    if sys.argv[1]=="stage":
        prepare()
    else:
        photograph(int(sys.argv[1]))
