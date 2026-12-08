"""Import paint maps and bind them exclusively to the installed forward door in the isolated host."""
import hashlib
import json
import os
import struct
from pathlib import Path

import unreal as u

LAB=Path(os.environ["WF_PAINT_LAB"])
OUT=LAB/"Automation/Evidence/DoorPaint749/finish"
HOST=LAB/"Automation/Work/Release382Assets"
assert Path(u.Paths.project_dir()).resolve()==HOST.resolve()
assert "-nullrhi" in u.SystemLibrary.get_command_line().lower()
phase=os.environ["WF_PAINT_PHASE"]
assert phase in ("create","reopen")
door_path="/Game/Wayfarer/Inspection514/Exterior/Meshes/SM_C03_CargoDoor_Fore"
old_path="/Game/Wayfarer/Inspection514/Exterior/Materials/MI_C03_exterior514_mat_0028"
folder="/Game/Wayfarer/DoorPaint749"
new_path=folder+"/MI_C03_ForeDoorPaint"
lib=u.EditorAssetLibrary
edit=u.MaterialEditingLibrary
sub=u.get_default_object(u.StaticMeshEditorSubsystem)
source=json.loads((OUT/"paint.json").read_bytes())


def path(asset):
    return asset.get_path_name().split(".")[0]


def save(asset):
    assert lib.save_loaded_asset(asset,False),path(asset)


def inspect(mesh):
    assert mesh.get_num_lods()==mesh.get_num_sections(0)==1
    vertices,indices,normals,uv,tangents=u.ProceduralMeshLibrary.get_section_from_static_mesh(mesh,0,0)
    h=hashlib.sha256()
    for values,fmt,coords in ((vertices,"<3f",("x","y","z")),(normals,"<3f",("x","y","z")),
                              (uv,"<2f",("x","y"))):
        for val in values:h.update(struct.pack(fmt,*(getattr(val,k) for k in coords)))
    for i in indices:h.update(struct.pack("<I",int(i)))
    for t in tangents:
        v=t.tangent_x
        h.update(struct.pack("<3f?",v.x,v.y,v.z,t.flip_tangent_y))
    return dict(geometrySHA256=h.hexdigest(),triangles=len(indices)//3,vertices=len(vertices),
                uvChannels=sub.get_num_uv_channels(mesh,0),slot=str(mesh.static_materials[0].material_slot_name),
                collision=[sub.get_simple_collision_count(mesh),str(mesh.get_editor_property("body_setup").get_editor_property("collision_trace_flag"))])


mesh=lib.load_asset(door_path)
base=lib.load_asset(old_path)
assert isinstance(mesh,u.StaticMesh) and isinstance(base,u.MaterialInstanceConstant)
shape=inspect(mesh)
assert shape["triangles"]==1544 and shape["uvChannels"]==2 and shape["slot"]=="mat_0028"
if phase=="create":
    assert path(mesh.get_material(0))==old_path
    (OUT/"shape-stock.json").write_text(json.dumps(shape,indent=2),encoding="utf-8")
else:assert shape==json.loads((OUT/"shape-stock.json").read_bytes())
maps={}
for param,suffix in (("BaseColor","BC"),("ORM","ORM")):
    name="T_C03_ForeDoorPaint_"+suffix
    png=OUT/"textures"/(name+".png")
    assert hashlib.sha256(png.read_bytes()).hexdigest()==source["textures"][png.name]
    dest=folder+"/"+name
    stock=edit.get_material_instance_texture_parameter_value(base,param)
    if phase=="create":
        task=u.AssetImportTask()
        task.filename=str(png)
        task.destination_path=folder
        task.destination_name=name
        task.replace_existing=True
        task.automated=True
        u.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
        assert len(task.imported_object_paths)==1
        tex=lib.load_asset(dest)
        for k in ("compression_settings","compression_no_alpha","srgb","lod_group","mip_gen_settings","lod_bias","never_stream","virtual_texture_streaming"):
            tex.set_editor_property(k,stock.get_editor_property(k))
        save(tex)
    tex=lib.load_asset(dest)
    assert tex.srgb==(param=="BaseColor") and tex.compression_no_alpha
    assert tex.compression_settings==stock.compression_settings and tex.blueprint_get_size_x()==2048 and tex.blueprint_get_size_y()==2048
    maps[param]=tex
if phase=="create":
    mi=lib.load_asset(new_path) if lib.does_asset_exist(new_path) else lib.duplicate_asset(old_path,new_path)
    assert mi and mi.parent==base.parent
    for p,tex in maps.items():
        edit.set_material_instance_texture_parameter_value(mi,p,tex)
    edit.update_material_instance(mi)
    save(mi)
    mesh.set_material(0,mi)
    save(mesh)
mi=mesh.get_material(0)
assert path(mi)==new_path and mi.parent==base.parent
assert all(edit.get_material_instance_texture_parameter_value(mi,k)==v for k,v in maps.items())
normal=edit.get_material_instance_texture_parameter_value(base,"Normal")
assert normal and normal==edit.get_material_instance_texture_parameter_value(mi,"Normal")
assert inspect(mesh)==shape
rec=dict(passed=True,shape=shape,mesh=door_path,originalInstance=old_path,privateInstance=path(mi),
         parent=path(mi.parent),normal=path(normal),textures={k:path(t) for k,t in maps.items()})
(OUT/(phase+".json")).write_text(json.dumps(rec,indent=2),encoding="utf-8")
