"""Fine plain-weave pillowcase. Offline swatch authoring and isolated Unreal import."""
import json
import os
from pathlib import Path
import runpy

LAB = Path(os.environ["WF_DECK_LAB"]) if "WF_DECK_LAB" in os.environ else Path(__file__).resolve().parents[2]
OUT = LAB/"Automation/Evidence/K01BeddingStudy/turned-back-b/pillow-b-fit"
FOLDER = "/Game/Wayfarer/BunkPillowB"
MATERIAL = "M_K01_PillowCotton"
TEXTURE = "T_K01_PillowCotton_"


def swatch():
    import numpy as np
    from PIL import Image

    size = 512
    v,u = (np.indices((size,size),dtype=float)+.5)/size
    tau = 2*np.pi
    # A 118 mm tile, with 112 warp and 96 weft yarns. Integer-frequency
    # disturbances remain continuous across both wrap boundaries.
    wx = 112*u + .10*np.sin(tau*(2*u+3*v)) + .054*np.sin(tau*(3*u-7*v))
    wy = 96*v + .085*np.sin(tau*(2*u-3*v)) + .043*np.sin(tau*(7*u+2*v))
    warp_height = np.cos(tau*wx)
    weft_height = np.cos(tau*wy)
    crossover = .5+.5*np.tanh(3*np.cos(np.pi*wx)*np.cos(np.pi*wy))
    yarn = crossover*warp_height+(1-crossover)*weft_height
    rng = np.random.default_rng(776)
    per_warp = rng.normal(0,1,112)[np.floor(wx+.5).astype(int)%112]
    per_weft = rng.normal(0,1,96)[np.floor(wy+.5).astype(int)%96]
    yarn_tone = per_warp*crossover+per_weft*(1-crossover)
    # Random yarn thickness and short fibre clusters. A periodic modulation
    # across both directions read as broad plaid in the first client capture.
    frequencies = np.fft.fftfreq(size)
    radius = frequencies[:,None]**2+frequencies[None,:]**2
    fibres = np.fft.ifft2(np.fft.fft2(rng.normal(size=(size,size)))*
                          np.exp(-radius/(2*.055**2))).real
    fibres /= fibres.std()
    woven = yarn+.10*yarn_tone+.05*fibres
    variation = 9.2*yarn+2.0*yarn_tone+2.2*fibres+.9*rng.normal(size=(size,size))
    srgb = np.array([137.,135.,132.]) + variation[:,:,None]*np.array([1.,.99,.98])
    folder = OUT/"textures"
    folder.mkdir(parents=True,exist_ok=True)
    Image.fromarray(np.rint(np.clip(srgb,0,255)).astype("uint8")).save(folder/(TEXTURE+"BC.png"))
    dx = (np.roll(woven,-1,1)-np.roll(woven,1,1))*.12
    dy = (np.roll(woven,-1,0)-np.roll(woven,1,0))*.12
    normal = np.stack((-dx,dy,np.ones_like(dx)),axis=-1)
    normal /= np.linalg.norm(normal,axis=-1,keepdims=True)
    Image.fromarray(np.rint((normal*.5+.5)*255).astype("uint8")).save(folder/(TEXTURE+"N.png"))


def native():
    import unreal as ue

    assert Path(ue.Paths.project_dir()).resolve()==(LAB/"Automation/Work/Release382Assets").resolve()
    assert "-nullrhi" in ue.SystemLibrary.get_command_line().lower()
    folder = Path(os.environ["WF_VISUAL_STUDY_DIR"]).resolve()
    phase = os.environ["WF_DECK_PHASE"]
    assert folder.parent == OUT.parent and phase in ("import","reopen")
    lib = ue.EditorAssetLibrary
    edit = ue.MaterialEditingLibrary
    tools = ue.AssetToolsHelpers.get_asset_tools()
    textures = {}
    for suffix in ("BC","N"):
        name = TEXTURE+suffix
        path = FOLDER+"/"+name
        compression = (ue.TextureCompressionSettings.TC_NORMALMAP if suffix=="N"
                       else ue.TextureCompressionSettings.TC_DEFAULT)
        if phase=="import":
            assert not lib.does_asset_exist(path),path
            task = ue.AssetImportTask()
            task.filename = str(folder/"textures"/(name+".png"))
            task.destination_path,task.destination_name = FOLDER,name
            task.automated = True
            tools.import_asset_tasks([task])
            assert len(task.imported_object_paths)==1,name
            tex = lib.load_asset(path)
            tex.set_editor_property("compression_settings",compression)
            tex.set_editor_property("srgb",suffix=="BC")
            assert lib.save_loaded_asset(tex,False)
        tex = lib.load_asset(path)
        assert tex.srgb==(suffix=="BC") and tex.compression_settings==compression
        assert tex.address_x==tex.address_y==ue.TextureAddress.TA_WRAP
        textures[suffix] = tex
    path = FOLDER+"/"+MATERIAL
    if phase=="import":
        assert not lib.does_asset_exist(path),path
        mat = tools.create_asset(MATERIAL,FOLDER,ue.Material,ue.MaterialFactoryNew())
        for suffix,prop in (("BC",ue.MaterialProperty.MP_BASE_COLOR),("N",ue.MaterialProperty.MP_NORMAL)):
            node = edit.create_material_expression(mat,ue.MaterialExpressionTextureSample)
            node.set_editor_property("texture",textures[suffix])
            node.set_editor_property("sampler_type",ue.MaterialSamplerType.SAMPLERTYPE_NORMAL if suffix=="N"
                                     else ue.MaterialSamplerType.SAMPLERTYPE_COLOR)
            assert edit.connect_material_property(node,"RGB",prop)
        for value,prop in ((.88,ue.MaterialProperty.MP_ROUGHNESS),(.21,ue.MaterialProperty.MP_SPECULAR)):
            node = edit.create_material_expression(mat,ue.MaterialExpressionConstant)
            node.set_editor_property("r",value)
            assert edit.connect_material_property(node,"",prop)
        edit.recompile_material(mat)
        assert lib.save_loaded_asset(mat,False)
    assert lib.load_asset(path)
    runpy.run_path(str(LAB/"Tools/CargoDeck753/native.py"),run_name="__main__")
    record = dict(material=path,textures={key:tex.get_path_name() for key,tex in textures.items()})
    geo = json.loads((folder/"geometry.json").read_bytes())
    if "fibrePanel" in geo:
        mesh = lib.load_asset(geo["assets"]["part_01297"]["asset"])
        verts,_,_,uvs,*_ = ue.ProceduralMeshLibrary.get_section_from_static_mesh(mesh,0,0)
        coords = [(p.x,p.y,p.z) for p in verts]
        witness = []
        for marker in geo["fibrePanel"]["uvWitnesses"]:
            x,y,z = marker["localCm"]
            errors = [(a-x)**2+(b-y)**2+(c-z)**2 for a,b,c in coords]
            i = errors.index(min(errors))
            assert errors[i]<.025**2,marker
            got = [uvs[i].x,uvs[i].y]
            assert max(abs(a-b) for a,b in zip(got,marker["uv"]))<.002,(got,marker)
            witness.append(got)
        record["panelUvWitnesses"] = witness
    (folder/("cotton-"+phase+".json")).write_text(json.dumps(record,indent=2),encoding="utf8")


if "WF_DECK_PHASE" in os.environ:
    native()
elif __name__=="__main__":
    swatch()
