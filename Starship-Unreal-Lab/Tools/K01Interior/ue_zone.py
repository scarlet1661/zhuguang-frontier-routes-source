"""Import zone meshes and resolve every finish against the R34 material library."""
import json
import os
from pathlib import Path
import unreal as ue

out = Path(os.environ["K01_NATIVE_OUT"])
library = ue.EditorAssetLibrary
pipeline = ue.new_object(ue.InterchangeGenericAssetsPipeline)
pipeline.set_editor_property("use_source_name_for_asset", False)
common = pipeline.get_editor_property("common_meshes_properties")
common.set_editor_property("recompute_normals", False)
common.set_editor_property("recompute_tangents", True)
mesh_pipeline = pipeline.get_editor_property("mesh_pipeline")
mesh_pipeline.set_editor_property("build_nanite", False)
mesh_pipeline.set_editor_property("collision", False)
pipeline.get_editor_property("material_pipeline").set_editor_property("import_materials", False)
params = ue.ImportAssetParameters()
params.is_automated = True
params.replace_existing = True
params.override_pipelines = [ue.SoftObjectPath(pipeline.get_path_name())]
manager = ue.InterchangeManager.get_interchange_manager_scripted()
result = {}
for zone in json.loads((out/"zones.json").read_bytes()):
    folder = out / zone
    spec = json.loads((folder/"spec.json").read_bytes())
    materials = {}
    for finish in ("Walk1045","Touch1045","Percale1041","Seal1038","Cast1038","Mould1038","Liner1037","Tread1037","Deck1036","Ivory1036","Anodic1036","Twill1036","Canvas1036","Coat1035","Glaze1035","Tin1035","Satin1033","Mess1031","Wood1031","Enamel1032","Basin1032","Linen1032"):
        if spec["root"]+"/MI_"+finish not in spec["materials"].values():continue
        root=spec["root"]
        assets=ue.AssetToolsHelpers.get_asset_tools()
        edit=ue.MaterialEditingLibrary
        mi=assets.create_asset("MI_"+finish,root,ue.MaterialInstanceConstant,ue.MaterialInstanceConstantFactoryNew())
        edit.set_material_instance_parent(mi,library.load_asset("/Game/K01HelmNative/Materials/M_Cabin_CoatBON"))
        for channel in ("BaseColor","ORM","Normal"):
            name="T_"+finish+"_"+channel
            task=ue.AssetImportTask()
            task.filename=str(folder/(name+".png"))
            task.destination_path=root
            task.destination_name=name
            task.automated=True
            task.save=False
            assets.import_asset_tasks([task])
            tex=library.load_asset(root+"/"+name)
            tex.set_editor_property("srgb",channel=="BaseColor")
            if channel!="BaseColor":
                tex.set_editor_property("compression_settings",ue.TextureCompressionSettings.TC_MASKS if channel=="ORM" else ue.TextureCompressionSettings.TC_NORMALMAP)
            tex.modify()
            if not library.save_loaded_asset(tex,False):raise RuntimeError(name)
            edit.set_material_instance_texture_parameter_value(mi,channel,tex)
            if edit.get_material_instance_texture_parameter_value(mi,channel)!=tex:raise RuntimeError(channel)
        edit.update_material_instance(mi)
        if not library.save_loaded_asset(mi,False):raise RuntimeError(root)
    for lens in ("MI_Frost1037","MI_OpalPort1035","MI_OpalStar1035"):
        if spec["root"]+"/"+lens not in spec["materials"].values():continue
        root=spec["root"]
        mi=assets.create_asset(lens,root,ue.MaterialInstanceConstant,ue.MaterialInstanceConstantFactoryNew())
        edit.set_material_instance_parent(mi,library.load_asset(root+"/MI_Coat1035"))
        edit.set_material_instance_vector_parameter_value(mi,"SurfaceEmission",ue.LinearColor(1.08,.92,.69,1) if lens=="MI_Frost1037" else ue.LinearColor(0,0,0,1))
        edit.update_material_instance(mi)
        if not library.save_loaded_asset(mi,False):raise RuntimeError(lens)
    for key, path in spec["materials"].items():
        mat = library.load_asset(path)
        if not isinstance(mat, ue.MaterialInstanceConstant):
            raise ValueError(path)
        materials[key] = mat
    source = ue.InterchangeManager.create_source_data(str(folder/"K01-helm.glb"))
    if not manager.import_asset(spec["root"], source, params):
        raise RuntimeError(zone)
    tiny = json.loads((folder/"degenerate-source.json").read_bytes())
    audit = []
    for row in spec["modules"]:
        mesh = library.load_asset(row["asset"])
        if not isinstance(mesh, ue.StaticMesh):
            raise ValueError(row["asset"])
        slots = []
        for i, slot in enumerate(mesh.get_editor_property("static_materials")):
            key = str(slot.get_editor_property("material_slot_name"))
            if key not in materials:
                key = str(slot.get_editor_property("imported_material_slot_name"))
            mesh.set_material(i, materials[key])
            slots.append(materials[key].get_name())
        if not library.save_loaded_asset(mesh, False):
            raise RuntimeError(mesh.get_name())
        count = mesh.get_num_triangles(0)
        bounds = mesh.get_bounding_box()
        endpoints = [[v.x, v.y, v.z] for v in (bounds.min, bounds.max)]
        error = max(abs(x-y) for pair, target in zip(endpoints, row["bounds"]) for x,y in zip(pair,target))
        if error > 0.03 or not row["triangles"]-tiny[mesh.get_name()] <= count <= row["triangles"] or mesh.get_num_tex_coords(0)<2:
            raise RuntimeError(str((row, endpoints, count, error)))
        audit.append(dict(mesh=mesh.get_name(), triangles=count, boundsErrorCm=error, slots=slots))
    result[zone] = audit
(out/"imported.json").write_text(json.dumps(result, indent=1), encoding="utf8")
