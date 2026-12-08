"""Isolated editor commandlet. Replace only the shoulder and cowl material references."""
import json
import os
from pathlib import Path

import unreal as u

dest = Path(os.environ["WF_SKIN941"])
assert Path(u.Paths.project_dir()).resolve() == Path(os.environ["WF_SKIN941_HOST"]).resolve()
create = os.environ["WF_SKIN941_PHASE"] == "create"
spec = json.loads((dest/"recipe.json").read_bytes())
folder = "/Game/K01HullSkin941/"
lib, edit = u.EditorAssetLibrary, u.MaterialEditingLibrary
prop = u.MaterialProperty
typ = u.CustomMaterialOutputType


def path(obj):
    return obj.get_path_name().split(".")[0]


def load(name):
    value = lib.load_asset(name)
    assert value, name
    return value


def save(obj):
    assert lib.save_loaded_asset(obj, False), path(obj)


def duplicate(name, target):
    if create:
        assert not lib.does_asset_exist(target), target
        assert lib.duplicate_asset(name, target), target
    return load(target)


def node(mat, kind, **props):
    out = edit.create_material_expression(mat, kind)
    for k,v in props.items():
        out.set_editor_property(k,v)
    return out


def connect(src, channel, target, target_pin=""):
    assert edit.connect_material_expressions(src,channel,target,target_pin), (channel,target_pin)


def custom(mat, name, hlsl, kind, **inputs):
    n=node(mat,u.MaterialExpressionCustom,description=name,code=hlsl,output_type=kind)
    args=[]
    for k in inputs:
        a=u.CustomInput()
        a.set_editor_property("input_name",k)
        args.append(a)
    n.set_editor_property("inputs",args)
    for k,(src,pin) in inputs.items():
        connect(src,pin,n,k)
    return n


def layer(mat,tex):
    props=[prop.MP_BASE_COLOR,prop.MP_ROUGHNESS,prop.MP_METALLIC]
    old=[]
    for p in props:
        n=edit.get_material_property_input_node(mat,p)
        assert n,(path(mat),p)
        port=str(edit.get_material_property_input_node_output_name(mat,p))
        old.append((n, "" if port in ("NAME_None","None") else port))
    ps=u.MaterialPositionTransformSource
    local=node(mat,u.MaterialExpressionTransformPosition,transform_source_type=ps.TRANSFORMPOSSOURCE_WORLD,
               transform_type=ps.TRANSFORMPOSSOURCE_LOCAL)
    connect(node(mat,u.MaterialExpressionWorldPosition),"",local)
    offset=node(mat,u.MaterialExpressionVectorParameter,parameter_name="SkinShipPivotCm",
                default_value=u.LinearColor(0,0,0,1))
    role=node(mat,u.MaterialExpressionScalarParameter,parameter_name="SkinTop",default_value=0.)
    pos=custom(mat,"Skin coordinates in ship rest frame","return Loc + Offset;",typ.CMOT_FLOAT3,
               Loc=(local,""),Offset=(offset,""))
    # MAIN846 moved the starboard panel 24 cm forward. Recover the station
    # used to form its rim, including the eased transition at the last louvre.
    pat=custom(mat,"Rest stations of formed shoulder",
               """if(Top>.5)return Q; float x=Q.x;
               if(Q.y>0.){float t=saturate((Q.x+437.)/56.);
               t=saturate(t-(32.*t+24.*t*t*(3.-2.*t)-(Q.x+437.))/(32.+144.*t*(1.-t)));
               t=saturate(t-(32.*t+24.*t*t*(3.-2.*t)-(Q.x+437.))/(32.+144.*t*(1.-t)));
               x-=24.*t*t*(3.-2.*t);} float k=.038*(x+875.);
               float v=Q.z>=185.+k?Q.z-k:Q.z/(1.+k/185.);
               return float3(x,Q.y,v);""",typ.CMOT_FLOAT3,Q=(pos,""),Top=(role,""))
    uv=custom(mat,"Shoulder elevation or cowl plan",
              "return float2((Q.x+1260.)/1130.,Top>.5 ? .5+.5*saturate((abs(Q.y)-220.)/525.) : .5*saturate((Q.z+60.)/440.));",
              typ.CMOT_FLOAT2,Q=(pat,""),Top=(role,""))
    sample=node(mat,u.MaterialExpressionTextureSample,texture=tex,sampler_type=u.MaterialSamplerType.SAMPLERTYPE_MASKS)
    connect(uv,"",sample,"UVs")
    # Preserve the low-frequency shape of the pressed seams in grazing views,
    # even when the mip filter averages out a whole row of small fasteners.
    weights=custom(mat,"Pressed lap joint and exposed rim",
                   """float y=abs(Q.y);
                   float g=smoothstep(-1230.,-1212.,Q.x)*(1.-smoothstep(-198.,-175.,Q.x));
                   g*= Top>.5 ? smoothstep(265.,290.,y)*smoothstep(130.,161.,Q.z) : smoothstep(343.,365.,y);
                   float arch=.00049*(y-405.)*(y-405.)-.085*(y-405.);
                   float a=Q.x+1082.-arch,b=Q.x+965.-arch;
                   float d=Top>.5 ? (abs(a)<abs(b)?a:b) : Q.z-203.5;
                   float reach=Top>.5 ? smoothstep(310.,321.,y)*(1.-smoothstep(645.,657.,y)) :
                                  smoothstep(-938.,-921.,Q.x)*(1.-smoothstep(-219.,-201.,Q.x));
                   float aa=clamp(fwidth(d)*.45,.3,2.8);
                   float shadow=1.-smoothstep(.8,2.4+aa,abs(d));
                   float bevel=1.-smoothstep(.55,2.2+aa,abs(d-3.3));
                   float relief=reach*(-.72*shadow+.32*bevel);
                   float coat=clamp((Mask.r*2.-1.)+.72*relief,-.94,.62);
                   return float3(coat*g,Mask.g*g,Mask.b*g);""",
                   typ.CMOT_FLOAT3,Q=(pat,""),Top=(role,""),Mask=(sample,"RGB"))
    for p,prev,(name,kind,body) in zip(props,old,[
            ("Coat, recessed lines and worn metal",typ.CMOT_FLOAT3,
             "float3 c=Orig*(1.+.96*W.r-.25*W.b); return lerp(c,float3(.28,.30,.305),W.g*.93);"),
            ("Contact polish and paint texture",typ.CMOT_FLOAT1,
             "return saturate(lerp(Orig+.27*W.r-.20*W.b,.30,W.g));"),
            ("Exposed rim and fasteners",typ.CMOT_FLOAT1,"return lerp(Orig,.90,W.g);")]):
        n=custom(mat,name,body,kind,Orig=prev,W=(weights,""))
        assert edit.connect_material_property(n,"",p)
    edit.recompile_material(mat)
    save(mat)


texname="T_K01_ShoulderSkin_Masks"
if create:
    task=u.AssetImportTask()
    task.filename=spec["png"]
    task.destination_path=folder.rstrip("/")
    task.destination_name=texname
    task.automated=True
    u.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    assert len(task.imported_object_paths)==1
tex=load(folder+texname)
if create:
    tex.srgb=False
    tex.compression_settings=u.TextureCompressionSettings.TC_MASKS
    tex.compression_no_alpha=True
    tex.never_stream=True
    tex.address_x=tex.address_y=u.TextureAddress.TA_CLAMP
    save(tex)
assert not tex.srgb and tex.blueprint_get_size_x()==2048
parent_name=spec["parent"]
mat=duplicate(parent_name,folder+"M_K01_ShoulderSkin")
if create:
    layer(mat,tex)
result={}
sub=u.get_default_object(u.StaticMeshEditorSubsystem)
for part,r in spec["meshes"].items():
    mesh=load(r["asset"])
    slots=[str(s.material_slot_name) for s in mesh.static_materials]
    assert slots==r["slots"]
    for idx,slot in enumerate(slots):
        original=r["materials"][slot]
        if slot not in r["overrides"]:
            assert path(mesh.get_material(idx))==original,(part,slot)
            continue
        src=load(original)
        assert path(src.parent)==parent_name,(original, path(src.parent))
        mi=duplicate(original,r["overrides"][slot])
        if create:
            assert path(mesh.get_material(idx))==original,(part,slot)
            edit.set_material_instance_parent(mi,mat)
            edit.set_material_instance_vector_parameter_value(mi,"SkinShipPivotCm",u.LinearColor(*r["pivot"],1))
            edit.set_material_instance_scalar_parameter_value(mi,"SkinTop",float(slot!="K01_SageFrame"))
            edit.update_material_instance(mi)
            save(mi)
            mesh.set_material(idx,mi)
        assert mesh.get_material(idx)==mi and mi.parent==mat
        for key in edit.get_vector_parameter_names(src):
            assert edit.get_material_instance_vector_parameter_value(mi,key)==edit.get_material_instance_vector_parameter_value(src,key),key
    if create:
        save(mesh)
    triangles=sum(len(u.ProceduralMeshLibrary.get_section_from_static_mesh(mesh,0,i)[1])//3 for i in range(mesh.get_num_sections(0)))
    assert triangles==r["triangles"],(part,triangles,r["triangles"])
    result[part]=dict(asset=path(mesh),triangles=triangles,slots=slots,materials=[path(mesh.get_material(i)) for i in range(len(slots))],
                      collisions=sub.get_simple_collision_count(mesh),lods=mesh.get_num_lods())
(dest/("create.json" if create else "reopen.json")).write_text(json.dumps(result,indent=2))
