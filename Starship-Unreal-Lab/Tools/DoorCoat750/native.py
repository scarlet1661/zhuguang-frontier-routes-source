"""Attach a private, component-local paint layer to the selected mobile C-03 door faces."""
import hashlib
import json
import os
import struct
from pathlib import Path

import unreal as u

LAB=Path(os.environ["WF_DOOR_LAB"])
OUT=LAB/"Automation/Evidence/DoorCoat750"
assert Path(u.Paths.project_dir()).resolve()==(LAB/"Automation/Work/Release382Assets").resolve()
assert "-nullrhi" in u.SystemLibrary.get_command_line().lower()
phase=os.environ["WF_DOOR_PHASE"]
assert phase in ("create","reopen")
create=phase=="create"
spec=json.loads((OUT/"coats.json").read_bytes())
folder="/Game/Wayfarer/DoorCoat750/"
texture_name="T_C03_DoorCoat_Masks"
lib=u.EditorAssetLibrary
edit=u.MaterialEditingLibrary
sub=u.get_default_object(u.StaticMeshEditorSubsystem)
prop=u.MaterialProperty


def path(obj):
    return obj.get_path_name().split(".")[0]


def load(name):
    value=lib.load_asset(name)
    assert value,name
    return value


def copy(original,dest):
    if create:
        assert not lib.does_asset_exist(dest),dest
        assert lib.duplicate_asset(original,dest),dest
    return load(dest)


def save(obj):
    assert lib.save_loaded_asset(obj,False),path(obj)


def inspect(mesh):
    h=hashlib.sha256()
    assert mesh.get_num_lods()==1
    sections=mesh.get_num_sections(0)
    triangles=0
    for i in range(sections):
        vertices,ind,normals,uv,tangents=u.ProceduralMeshLibrary.get_section_from_static_mesh(mesh,0,i)
        triangles+=len(ind)//3
        for data,keys in ((vertices,"xyz"),(normals,"xyz"),(uv,"xy")):
            for a in data:h.update(struct.pack("<"+"f"*len(keys),*(getattr(a,k) for k in keys)))
        for j in ind:h.update(struct.pack("<I",int(j)))
        for t in tangents:
            a=t.tangent_x
            h.update(struct.pack("<3f?",a.x,a.y,a.z,t.flip_tangent_y))
    return dict(triangles=triangles,hash=h.hexdigest(),sections=sections,
        slots=[str(m.material_slot_name) for m in mesh.static_materials],uvChannels=sub.get_num_uv_channels(mesh,0),
        collisions=sub.get_simple_collision_count(mesh),trace=str(mesh.get_editor_property("body_setup").get_editor_property("collision_trace_flag")))


def expr(mat,kind,**properties):
    node=edit.create_material_expression(mat,kind)
    for k,v in properties.items():node.set_editor_property(k,v)
    return node


def connect(source,output,destination,pin):
    assert edit.connect_material_expressions(source,output,destination,pin),(source,output,destination,pin)


def custom(mat,label,code,typ,inputs):
    obj=expr(mat,u.MaterialExpressionCustom,description=label,code=code,output_type=typ)
    pins=[]
    for key in inputs:
        pin=u.CustomInput()
        pin.set_editor_property("input_name",key)
        pins.append(pin)
    obj.set_editor_property("inputs",pins)
    for pin,(src,out) in inputs.items():connect(src,out,obj,pin)
    return obj


def vector(mat,name):
    return expr(mat,u.MaterialExpressionVectorParameter,parameter_name="C03Door"+name,
                default_value=u.LinearColor(0,0,0,1))


def previous(mat,p):
    node=edit.get_material_property_input_node(mat,p)
    assert node,(path(mat),p)
    name=str(edit.get_material_property_input_node_output_name(mat,p))
    return node,("" if name in ("None","NAME_None") else name)


def original_outputs(mat):
    return {str(p):(n.get_class().get_name(),str(edit.get_material_property_input_node_output_name(mat,p))) if n else None
        for p in (prop.MP_NORMAL,prop.MP_AMBIENT_OCCLUSION,prop.MP_EMISSIVE_COLOR,prop.MP_WORLD_POSITION_OFFSET)
        for n in [edit.get_material_property_input_node(mat,p)]}


def layer(mat,tex):
    typ=u.CustomMaterialOutputType
    properties=[prop.MP_BASE_COLOR,prop.MP_ROUGHNESS,prop.MP_METALLIC]
    underlying=[previous(mat,p) for p in properties]
    ps=u.MaterialPositionTransformSource
    local=expr(mat,u.MaterialExpressionTransformPosition,
        transform_source_type=ps.TRANSFORMPOSSOURCE_WORLD,transform_type=ps.TRANSFORMPOSSOURCE_LOCAL)
    connect(expr(mat,u.MaterialExpressionWorldPosition),"",local,"")
    normal=expr(mat,u.MaterialExpressionTransform,transform_source_type=u.MaterialVectorCoordTransformSource.TRANSFORMSOURCE_WORLD,
        transform_type=u.MaterialVectorCoordTransform.TRANSFORM_LOCAL)
    connect(expr(mat,u.MaterialExpressionPixelNormalWS),"",normal,"")
    params={k:vector(mat,k) for k in ("Origin","AxisU","AxisV","Atlas","Facing")}
    uv=custom(mat,"C03 door rest-space coordinates",
        "float3 q=P-Origin; return Atlas.xy+Atlas.z*saturate(float2(dot(q,AxisU),dot(q,AxisV)));",
        typ.CMOT_FLOAT2,{"P":(local,""),**{k:(params[k],"") for k in ("Origin","AxisU","AxisV","Atlas")}})
    sample=expr(mat,u.MaterialExpressionTextureSample,texture=tex,sampler_type=u.MaterialSamplerType.SAMPLERTYPE_MASKS)
    connect(uv,"",sample,"UVs")
    weights=custom(mat,"C03 exterior enamel and joint contact",
        "float g=smoothstep(0.55,0.85,dot(normalize(N),Facing)); return float4((RGB.r*2-1)*g,RGB.g*g,RGB.b*g,g);",
        typ.CMOT_FLOAT4,{"N":(normal,""),"Facing":(params["Facing"],""),"RGB":(sample,"RGB")})
    bodies=[
        ("C03 paint colour",typ.CMOT_FLOAT3,
            "float3 c=Stock*lerp(float3(1,1,1),float3(.974,1,1.015),W.a)*(1+.20*W.r-.15*W.g); "
            "c=lerp(c,float3(.085,.105,.123),.38*W.g); return lerp(c,float3(.174,.204,.221),.58*W.b);"),
        ("C03 rubbed roughness",typ.CMOT_FLOAT1,"return saturate(Stock+.013*W.a+.055*W.r-.17*W.g-.08*W.b);"),
        ("C03 edge metal",typ.CMOT_FLOAT1,"return lerp(Stock,.82,.78*W.b);")]
    for p,old,(label,t,code) in zip(properties,underlying,bodies):
        node=custom(mat,label,code,t,{"Stock":old,"W":(weights,"")})
        assert edit.connect_material_property(node,"",p)
    edit.recompile_material(mat)
    save(mat)


png=OUT/(texture_name+".png")
assert hashlib.sha256(png.read_bytes()).hexdigest()==spec["atlasSHA256"]
if create:
    assert not lib.does_asset_exist(folder+texture_name)
    task=u.AssetImportTask()
    task.filename=str(png)
    task.automated=True
    task.destination_path=folder.rstrip("/")
    task.destination_name=texture_name
    u.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    assert len(task.imported_object_paths)==1
tex=load(folder+texture_name)
if create:
    for k,v in dict(srgb=False,compression_no_alpha=True,compression_settings=u.TextureCompressionSettings.TC_MASKS,
                    address_x=u.TextureAddress.TA_CLAMP,address_y=u.TextureAddress.TA_CLAMP).items():tex.set_editor_property(k,v)
    save(tex)
assert not tex.srgb and tex.blueprint_get_size_x()==tex.blueprint_get_size_y()==1024
parents={}
stock={}
result={}
for row in spec["doors"]:
    mesh=load(row["mesh"])
    assert len(mesh.static_materials)==1
    baseline=load(row["original"])
    assert path(baseline.parent)==row["parent"]
    src=row["parent"]
    if src not in parents:
        parent=copy(src,folder+src.split("/")[-1]+"_DoorCoat")
        if create:layer(parent,tex)
        assert original_outputs(parent)==original_outputs(baseline.parent)
        parents[src]=parent
    parent=parents[src]
    mi=copy(row["original"],row["instance"])
    if create:
        stock[row["name"]]=inspect(mesh)
        assert path(mesh.get_material(0))==row["original"]
        edit.set_material_instance_parent(mi,parent)
        for key in ("origin","axisU","axisV","atlas","facing"):
            value=u.LinearColor(*row[key],1)
            edit.set_material_instance_vector_parameter_value(mi,"C03Door"+key[0].upper()+key[1:],value)
        edit.update_material_instance(mi)
        save(mi)
        mesh.set_material(0,mi)
        save(mesh)
    assert mi.parent==parent and mesh.get_material(0)==mi
    # Texture/colour parameters on the stock parent retain their exact effective values.
    for k in edit.get_texture_parameter_names(baseline):
        assert edit.get_material_instance_texture_parameter_value(baseline,k)==edit.get_material_instance_texture_parameter_value(mi,k)
    for k in edit.get_scalar_parameter_names(baseline):
        assert edit.get_material_instance_scalar_parameter_value(baseline,k)==edit.get_material_instance_scalar_parameter_value(mi,k)
    for k in edit.get_vector_parameter_names(baseline):
        assert edit.get_material_instance_vector_parameter_value(baseline,k)==edit.get_material_instance_vector_parameter_value(mi,k)
    for key in ("origin","axisU","axisV","atlas","facing"):
        v=edit.get_material_instance_vector_parameter_value(mi,"C03Door"+key[0].upper()+key[1:])
        assert max(abs(a-b) for a,b in zip((v.r,v.g,v.b),row[key]))<.0002,(row["name"],key)
    result[row["name"]]=dict(original=row["original"],privateInstance=path(mi),mesh=path(mesh),shape=inspect(mesh))
if create:(OUT/"stock-shapes.json").write_text(json.dumps(stock,indent=2),encoding="utf-8")
stock=json.loads((OUT/"stock-shapes.json").read_bytes())
assert all(stock[k]==v["shape"] for k,v in result.items())
record=dict(passed=True,doors=result,parents={k:path(v) for k,v in parents.items()},masks=path(tex))
(OUT/(phase+".json")).write_text(json.dumps(record,indent=2),encoding="utf-8")
