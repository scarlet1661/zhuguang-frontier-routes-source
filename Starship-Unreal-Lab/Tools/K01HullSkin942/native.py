"""Update the private 941 surface in the isolated host. All coordinates share the 941 camera-verified projection."""
import json
import os
from pathlib import Path
import unreal as u

dest=Path(os.environ["WF_SKIN942"])
assert Path(u.Paths.project_dir()).resolve()==Path(os.environ["WF_SKIN942_HOST"]).resolve()
create=os.environ["WF_SKIN942_PHASE"]=="create"
lib=u.EditorAssetLibrary
edit=u.MaterialEditingLibrary
root="/Game/K01HullSkin941/"
prop=u.MaterialProperty
mat=lib.load_asset(root+"M_K01_ShoulderSkin")

def save(obj):
    assert lib.save_loaded_asset(obj,False),obj.get_path_name()

def texture(name):
    if create:
        task=u.AssetImportTask()
        task.filename=str(dest/(name+".png"))
        task.destination_path=root.rstrip("/")
        task.destination_name=name
        task.automated=True
        task.replace_existing=True
        task.replace_existing_settings=True
        u.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
        assert len(task.imported_object_paths)==1,name
    tex=lib.load_asset(root+name)
    if create:
        tex.srgb=False
        tex.compression_settings=u.TextureCompressionSettings.TC_MASKS
        tex.compression_no_alpha=True
        tex.never_stream=True
        tex.address_x=tex.address_y=u.TextureAddress.TA_CLAMP
        save(tex)
    assert tex.blueprint_get_size_x()==2048 and not tex.srgb
    return tex

mask=texture("T_K01_ShoulderSkin_Masks")
slope=texture("T_K01_PressedSkin_Slope")
def link(a,out,b,pin):
    assert edit.connect_material_expressions(a,out,b,pin),(out,pin)

def expression(cls,**props):
    n=edit.create_material_expression(mat,cls)
    for k,v in props.items():
        n.set_editor_property(k,v)
    return n
def custom(label,code,inputs):
    n=expression(u.MaterialExpressionCustom,description=label,code=code,output_type=u.CustomMaterialOutputType.CMOT_FLOAT3)
    args=[]
    for name in inputs:
        a=u.CustomInput()
        a.set_editor_property("input_name",name)
        args.append(a)
    n.set_editor_property("inputs",args)
    for name,(src,port) in inputs.items():
        link(src,port,n,name)
    return n

def graph(output):
    pending=[edit.get_material_property_input_node(mat,output)]
    seen={}
    while pending:
        n=pending.pop()
        if n and n.get_path_name() not in seen:
            seen[n.get_path_name()]=n
            pending.extend(edit.get_inputs_for_material_expression(mat,n))
    return list(seen.values())

if create:
    nodes=graph(prop.MP_BASE_COLOR)
    descriptions={n.get_editor_property("description"):n for n in nodes if isinstance(n,u.MaterialExpressionCustom)}
    uv=descriptions["Shoulder elevation or cowl plan"]
    q=descriptions["Rest stations of formed shoulder"]
    role=next(n for n in nodes if isinstance(n,u.MaterialExpressionScalarParameter) and str(n.get_editor_property("parameter_name"))=="SkinTop")
    # Use a satin, directional metal response on the actual rolled lip.
    colour=descriptions["Coat, recessed lines and worn metal"]
    colour.set_editor_property("code","float3 c=Orig*(1.+.96*W.r-.18*W.b); return lerp(c,float3(.63,.64,.62),W.g*.95);")
    rough=edit.get_material_property_input_node(mat,prop.MP_ROUGHNESS)
    rough.set_editor_property("code","return saturate(lerp(Orig+.48*W.r-.29*W.b,.34,W.g));")
    sample=expression(u.MaterialExpressionTextureSample,texture=slope,sampler_type=u.MaterialSamplerType.SAMPLERTYPE_MASKS)
    link(uv,"",sample,"UVs")
    grad=custom("Formed sheet slope in ship axes",
        "float2 d=(S.rg-128./255.)*2.; float y=abs(Q.y); float g=Top>.5?smoothstep(265.,290.,y)*smoothstep(130.,161.,Q.z):smoothstep(343.,365.,y); return g*float3(d.x,Top>.5?d.y*sign(Q.y):0.,Top>.5?0.:d.y);",
        {"S":(sample,"RGB"),"Q":(q,""),"Top":(role,"")})
    tangent=expression(u.MaterialExpressionTransform,transform_source_type=u.MaterialVectorCoordTransformSource.TRANSFORMSOURCE_LOCAL,
                       transform_type=u.MaterialVectorCoordTransform.TRANSFORM_TANGENT)
    link(grad,"",tangent,"")
    normal=edit.get_material_property_input_node(mat,prop.MP_NORMAL)
    port=str(edit.get_material_property_input_node_output_name(mat,prop.MP_NORMAL)) if normal else ""
    if not normal:
        normal=expression(u.MaterialExpressionConstant3Vector,constant=u.LinearColor(0,0,1,1))
    n=custom("Pressed skin over stock paint normal","return normalize(float3(Base.xy+Slope.xy,Base.z));",
             {"Base":(normal,"" if port in ("None","NAME_None") else port),"Slope":(tangent,"")})
    assert edit.connect_material_property(n,"",prop.MP_NORMAL)
    edit.recompile_material(mat)
    save(mat)
assert any(isinstance(n,u.MaterialExpressionTextureSample) and n.get_editor_property("texture")==slope for n in graph(prop.MP_NORMAL))
assert any(isinstance(n,u.MaterialExpressionTextureSample) and n.get_editor_property("texture")==mask for n in graph(prop.MP_BASE_COLOR))
(dest/(os.environ["WF_SKIN942_PHASE"]+".json")).write_text(json.dumps({"mask":mask.get_path_name(),"slope":slope.get_path_name(),"parent":mat.get_path_name()}))
