"""Author a brushed, yarn-dyed check and import its private material in the berth test host."""
import json
import os
from pathlib import Path
import runpy
import sys

LAB = Path(os.environ.get("WF_DECK_LAB", Path(__file__).resolve().parents[2]))
BASE = LAB/"Automation/Evidence/K01BeddingStudy/turned-back-b"
TAILORED = "--tailored" in sys.argv or Path(os.environ.get("WF_VISUAL_STUDY_DIR","")).name=="blanket-wool-finish"
OUT = BASE/("blanket-wool-finish" if TAILORED else "blanket-drape")
FOLDER = "/Game/Wayfarer/BunkBlanket"
MATERIAL = "M_K01_BrushedCheck"
TEXTURE = "T_K01_BrushedCheck_"
TILE_CM = 72.


def make_texture():
    import numpy as np
    from PIL import Image

    size = 1024
    y,x = (np.indices((size,size),dtype=float)+.5)/size
    tau = 2*np.pi
    rng = np.random.default_rng(777)
    # Two repeats in one 72 cm swatch. The check is dyed into the warp and weft.
    # Yarn paths wander by less than a yarn width and meet across tile boundaries.
    u = x+.00054*np.sin(tau*(3*y+x))+.00029*np.cos(tau*(5*x-4*y))
    v = y+.00062*np.cos(tau*(2*x-y))+.00032*np.sin(tau*(6*x+3*y))
    def dyed(t,offset):
        distance = np.abs(((t-offset+.25)%.5)-.25)*TILE_CM
        main = np.clip((.76-distance)/.17,0,1)
        selvedge = np.clip((.14-np.abs(distance-1.11))/.11,0,1)
        return main+.28*selvedge

    warp, weft = 376*u, 360*v
    iw = np.floor(warp).astype(int)
    iv = np.floor(weft).astype(int)
    warp_rib = .5+.5*np.cos(tau*(warp-.5))
    weft_rib = .5+.5*np.cos(tau*(weft-.5))
    twill = (iw-iv)%4<2
    crossing = np.where(twill,.62+.16*warp_rib,.38-.16*weft_rib)
    wa,wb = dyed(u,.185),dyed(v,.115)
    dye = 1-(1-wa*(.40+.60*crossing))*(1-wb*(1.-.60*crossing))
    natural = np.array([150.,145.,117.])
    yarn_dye = np.array([47.,72.,66.])
    tone = rng.normal(size=376)[iw%376]*crossing+rng.normal(size=360)[iv%360]*(1-crossing)
    fx = np.fft.fftfreq(size)
    fibres = np.fft.ifft2(np.fft.fft2(rng.normal(size=(size,size)))*
                           np.exp(-(fx[:,None]**2+fx[None,:]**2)/(.055**2))).real
    fibres /= fibres.std()
    relief = crossing*warp_rib+(1.-crossing)*weft_rib
    fleck = 5.7*(relief-.5)+1.85*tone+.95*fibres
    color = natural+(yarn_dye-natural)*dye[:,:,None]+fleck[:,:,None]
    folder = OUT/"textures"
    folder.mkdir(parents=True,exist_ok=True)
    Image.fromarray(np.uint8(np.clip(color,0,255).round())).save(folder/(TEXTURE+"BC.png"))
    dx = .28*(np.roll(relief,-1,1)-np.roll(relief,1,1))
    dy = .28*(np.roll(relief,-1,0)-np.roll(relief,1,0))
    normal = np.stack((-dx,dy,np.ones_like(dx)),axis=2)
    normal /= np.linalg.norm(normal,axis=2,keepdims=True)
    Image.fromarray(np.uint8(np.rint((normal*.5+.5)*255))).save(folder/(TEXTURE+"N.png"))


def import_material():
    import unreal as ue

    assert Path(ue.Paths.project_dir()).resolve()==(LAB/"Automation/Work/Release382Assets").resolve()
    assert Path(os.environ["WF_VISUAL_STUDY_DIR"]).resolve()==OUT.resolve()
    assert "-nullrhi" in ue.SystemLibrary.get_command_line().lower()
    lib = ue.EditorAssetLibrary
    edit = ue.MaterialEditingLibrary
    tools = ue.AssetToolsHelpers.get_asset_tools()
    phase = os.environ["WF_DECK_PHASE"]
    assert phase in ("import","reopen")
    path = FOLDER+"/"+MATERIAL
    tex = {}
    for kind in ("BC","N"):
        name = TEXTURE+kind
        address = FOLDER+"/"+name
        compression = ue.TextureCompressionSettings.TC_DEFAULT if kind=="BC" else ue.TextureCompressionSettings.TC_NORMALMAP
        if phase=="import":
            assert not lib.does_asset_exist(address)
            task = ue.AssetImportTask()
            task.automated = True
            task.filename = str(OUT/"textures"/(name+".png"))
            task.destination_path, task.destination_name = FOLDER,name
            tools.import_asset_tasks([task])
            assert len(task.imported_object_paths)==1, name
            image = lib.load_asset(address)
            image.set_editor_property("compression_settings",compression)
            image.set_editor_property("srgb",kind=="BC")
            assert lib.save_loaded_asset(image,False)
        image = lib.load_asset(address)
        assert image.srgb==(kind=="BC") and image.compression_settings==compression
        assert image.address_x==image.address_y==ue.TextureAddress.TA_WRAP
        tex[kind] = image
    if phase=="import":
        assert not lib.does_asset_exist(path)
        mat = tools.create_asset(MATERIAL,FOLDER,ue.Material,ue.MaterialFactoryNew())
        for k,p in (("BC",ue.MaterialProperty.MP_BASE_COLOR),("N",ue.MaterialProperty.MP_NORMAL)):
            node = edit.create_material_expression(mat,ue.MaterialExpressionTextureSample)
            node.set_editor_property("texture",tex[k])
            node.set_editor_property("sampler_type",ue.MaterialSamplerType.SAMPLERTYPE_COLOR if k=="BC"
                                     else ue.MaterialSamplerType.SAMPLERTYPE_NORMAL)
            assert edit.connect_material_property(node,"RGB",p)
        for value,p in ((.93,ue.MaterialProperty.MP_ROUGHNESS),(.18,ue.MaterialProperty.MP_SPECULAR)):
            node = edit.create_material_expression(mat,ue.MaterialExpressionConstant)
            node.set_editor_property("r",value)
            assert edit.connect_material_property(node,"",p)
        edit.recompile_material(mat)
        assert lib.save_loaded_asset(mat,False)
    assert lib.load_asset(path)
    runpy.run_path(str(LAB/"Tools/CargoDeck753/native.py"),run_name="__main__")
    receipt = dict(material=path,textures={k:t.get_path_name() for k,t in tex.items()})
    (OUT/("weave-"+phase+".json")).write_text(json.dumps(receipt,indent=2),encoding="utf8")


if "WF_DECK_PHASE" in os.environ:
    import_material()
elif __name__=="__main__":
    if TAILORED:
        from blanket_finish import maps
        maps(OUT/"textures",TEXTURE)
    else:
        make_texture()
