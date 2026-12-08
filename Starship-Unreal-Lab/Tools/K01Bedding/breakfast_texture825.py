"""Replace just the egg-white portion of the accepted breakfast base colour atlas."""
import hashlib
import json
from pathlib import Path
import runpy

LAB = Path(__file__).resolve().parents[2]
BASE = LAB / "Automation/Evidence/K01Breakfast823/finish"
OUT = LAB / "Automation/Evidence/K01Breakfast825"
FOLDER = "/Game/Wayfarer/K01Breakfast823"
NAME = "T_K01_Breakfast_BC"
ASSET = FOLDER+"/"+NAME
PNG = OUT / "finish" / (NAME+".png")
ROUNDTRIP = OUT / "finish/reopened-source.tga"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verify_source():
    from PIL import Image, ImageChops
    old = BASE / PNG.name
    assert sha(old) == json.loads((BASE/"inputs.json").read_bytes())["atlas"]["images"][old.name]
    with Image.open(old) as first, Image.open(PNG) as second:
        assert first.mode == second.mode == "RGB" and first.size == second.size == (1024,512)
        diff = ImageChops.difference(first,second)
        bounds = diff.getbbox()
        assert bounds and bounds[2] <= 256 and bounds[3] <= 256, bounds
        unchanged = []
        for i in range(1,8):
            x,y = (i%4)*256,(i//4)*256
            box = (x,y,x+256,y+256)
            assert first.crop(box).tobytes() == second.crop(box).tobytes()
            unchanged.append(hashlib.sha256(first.crop(box).tobytes()).hexdigest())
    return dict(before=sha(old),after=sha(PNG),changedBounds=list(bounds),unchangedTileRGB=unchanged)


def verify_roundtrip():
    from PIL import Image
    with Image.open(ROUNDTRIP) as actual, Image.open(PNG) as expected:
        rgb = actual.convert("RGB")
        assert rgb.size == expected.size and rgb.tobytes() == expected.tobytes()
        pixels = hashlib.sha256(rgb.tobytes()).hexdigest()
    report = dict(reopenedSourceRGB=pixels,identicalToAuthoredPNG=True,**verify_source())
    (OUT/"finish/source-check.json").write_text(json.dumps(report,indent=2),encoding="utf8")


def editor_texture(phase):
    import unreal as ue
    assert phase in ("import","reopen")
    assert Path(ue.Paths.project_dir()).resolve() == LAB / "Automation/Work/Release382Assets"
    assert "-nullrhi" in ue.SystemLibrary.get_command_line().lower()
    lib = ue.EditorAssetLibrary
    keys = ("srgb","compression_settings","compression_no_alpha","address_x","address_y","mip_gen_settings",
            "lod_group","lod_bias","filter","flip_green_channel")
    tex = lib.load_asset(ASSET)
    settings = {k:str(tex.get_editor_property(k)) for k in keys}
    if phase == "import":
        task = ue.AssetImportTask()
        task.filename = str(PNG)
        task.destination_path,task.destination_name = FOLDER,NAME
        task.automated = task.replace_existing = task.save = True
        task.replace_existing_settings = False
        ue.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
        assert list(task.imported_object_paths) == [ASSET+"."+NAME]
    tex = lib.load_asset(ASSET)
    assert settings == {k:str(tex.get_editor_property(k)) for k in keys}
    assert tex.srgb and tex.get_editor_property("compression_no_alpha")
    assert tex.address_x == tex.address_y == ue.TextureAddress.TA_CLAMP
    assert Path(tex.get_editor_property("asset_import_data").get_first_filename()).resolve() == PNG
    material = runpy.run_path(str(Path(__file__).with_name("breakfast_finish823.py")))["editor_finishes"]("reopen")
    if phase == "reopen":
        export = ue.AssetExportTask()
        export.object,export.filename = tex,str(ROUNDTRIP)
        export.automated = export.replace_identical = True
        export.prompt = False
        export.exporter = ue.TextureExporterTGA()
        assert ue.Exporter.run_asset_export_task(export)
    (OUT/f"texture-{phase}.json").write_text(json.dumps(dict(
        source=sha(PNG),asset=ASSET,settings=settings,material=material),indent=2),encoding="utf8")
