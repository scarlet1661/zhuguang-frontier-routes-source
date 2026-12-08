"""Build isolated material variants from the installed graphs and retain their parameters."""
from pathlib import Path
import os,json
import unreal as u

dest=Path(os.environ["WF_947_OUT"])
assert Path(u.Paths.project_dir()).resolve()==Path(os.environ["WF_947_HOST"]).resolve()
create=os.environ["WF_947_PHASE"]=="create"
spec=json.loads((dest/"recipe.json").read_bytes())
lib,edit=u.EditorAssetLibrary,u.MaterialEditingLibrary
root="/Game/K01HullSkin947/"
prop=u.MaterialProperty
kind=u.CustomMaterialOutputType
def path(obj):return obj.get_path_name().split(".")[0]
def load(asset):
    obj=lib.load_asset(asset)
    assert obj,asset
    return obj
def dupe(src,to):
    assert not lib.does_asset_exist(to),to
    obj=lib.duplicate_asset(path(src),to)
    assert obj,to
    return obj
def save(obj):assert lib.save_loaded_asset(obj,False),path(obj)
def node(mat,cls,**fields):
    n=edit.create_material_expression(mat,cls)
    for k,v in fields.items():n.set_editor_property(k,v)
    return n
def link(a,port,b,pin):
    assert edit.connect_material_expressions(a,port,b,pin),(path(a),port,pin)
def custom(mat,label,code,out_type,**inputs):
    n=node(mat,u.MaterialExpressionCustom,description=label,code=code,output_type=out_type)
    args=[]
    for name in inputs:
        arg=u.CustomInput()
        arg.set_editor_property("input_name",name)
        args.append(arg)
    n.set_editor_property("inputs",args)
    for name,(source,port) in inputs.items():link(source,port,n,name)
    return n,""

texture_name="T_K01_FormedFinish"
if create:
    task=u.AssetImportTask()
    task.filename=str(dest/(texture_name+".png")); task.destination_path=root.rstrip("/")
    task.destination_name=texture_name;task.automated=True
    u.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    assert len(task.imported_object_paths)==1
tex=load(root+texture_name)
if create:
    tex.srgb=False
    tex.compression_settings=u.TextureCompressionSettings.TC_MASKS
    tex.compression_no_alpha=False
    tex.never_stream=True
    tex.address_x=tex.address_y=u.TextureAddress.TA_CLAMP
    save(tex)
assert tex.blueprint_get_size_x()==2048 and tex.blueprint_get_size_y()==1024 and not tex.srgb
def add_finish(mat,i):
    x0,x1,y0,y1=spec["bounds"][i]
    transforms=u.MaterialPositionTransformSource
    local=node(mat,u.MaterialExpressionTransformPosition,transform_source_type=transforms.TRANSFORMPOSSOURCE_WORLD,
               transform_type=transforms.TRANSFORMPOSSOURCE_LOCAL)
    link(node(mat,u.MaterialExpressionWorldPosition),"",local,"")
    origin=[(-366.4078,16.64055,138.25684)]*2+[(0,0,0),(0,446.5,-2.5)]
    shift="float3("+",".join(str(float(n)) for n in origin[i])+")"
    q=custom(mat,"Hull rest position","return P+"+shift+";",kind.CMOT_FLOAT3,P=(local,""))
    coord=["P.xz","P.yx","P.xz","P.xy"][i]
    gating=["smoothstep(245.,300.,P.y)","smoothstep(260.,285.,P.z)","smoothstep(310.,344.,P.y)","smoothstep(-1.8,-.1,P.z)"][i]
    uv=custom(mat,"Local sheet finish coverage",f"float2 t=({coord}-float2({x0}.,{y0}.))/float2({x1-x0}.,{y1-y0}.); "
        +f"return float3((clamp(t,.002,.998)+float2({i%2}.,{i//2}.))*.5,all(t>=0.)&&all(t<=1.)?{gating}:0.);",
        kind.CMOT_FLOAT3,P=q)
    xy=custom(mat,"Atlas coordinates","return U.xy;",kind.CMOT_FLOAT2,U=uv)
    sample=node(mat,u.MaterialExpressionTextureSample,texture=tex,sampler_type=u.MaterialSamplerType.SAMPLERTYPE_MASKS)
    link(*xy,sample,"UVs")
    s=(sample,"RGB");a=(sample,"A")
    direction=["float3(D.x,0.,D.y)","float3(D.y,D.x,0.)","float3(D.x,0.,D.y)","float3(D.x,D.y,0.)"][i]
    grad=custom(mat,"Sheet slope","float2 D=(S.rg-128./255.)*U.z; return "+direction+";",kind.CMOT_FLOAT3,S=s,U=uv)
    tan=node(mat,u.MaterialExpressionTransform,transform_source_type=u.MaterialVectorCoordTransformSource.TRANSFORMSOURCE_LOCAL,
             transform_type=u.MaterialVectorCoordTransform.TRANSFORM_TANGENT)
    link(*grad,tan,"")
    def previous(p,default):
        src=edit.get_material_property_input_node(mat,p)
        if src:
            port=str(edit.get_material_property_input_node_output_name(mat,p))
            return src,("" if port in ("None","NAME_None") else port)
        if isinstance(default,tuple):
            return node(mat,u.MaterialExpressionConstant3Vector,constant=u.LinearColor(*default,1)),""
        return node(mat,u.MaterialExpressionConstant,r=default),""
    base=previous(prop.MP_BASE_COLOR,(.18,.18,.18))
    bare=i>=2
    code=["float k=(S.b-128./255.)*.29+(S.g-128./255.)*.62; return Base*(1.+U.z*k);",
          "float k=(S.b-128./255.)*.36+(S.g-128./255.)*.64; return Base*(1.+U.z*k);",
          "return lerp(Base,float3(.33,.325,.296),U.z*A*.72);",
          "return lerp(Base,float3(.27,.255,.227),U.z*A*.94);"][i]
    bindings=[
        (prop.MP_BASE_COLOR,custom(mat,"Coating and worn contact finish",code,kind.CMOT_FLOAT3,Base=base,S=s,U=uv,A=a)),
        (prop.MP_NORMAL,custom(mat,"Sheet over original normal","return normalize(float3(N.xy+D.xy,N.z));",kind.CMOT_FLOAT3,N=previous(prop.MP_NORMAL,(0,0,1)),D=(tan,""))),
        (prop.MP_ROUGHNESS,custom(mat,"Rolled paint and contact polish","float f=(S.b-128./255.)*1.32-.21*A; "
           +("f-=.14*smoothstep(1.7,3.8,C.r/max(C.b,.012)); " if i==0 else "")
           +"return clamp(R+U.z*f,.04,1.);",kind.CMOT_FLOAT1,R=previous(prop.MP_ROUGHNESS,.5),C=base,S=s,U=uv,A=a))]
    if bare:
        bindings.append((prop.MP_METALLIC,custom(mat,"Contact at exposed edges",
            "return lerp(M,.69,U.z*smoothstep(.33,.77,A));",kind.CMOT_FLOAT1,M=previous(prop.MP_METALLIC,0),A=a,U=uv)))
    for p,(n,port) in bindings:assert edit.connect_material_property(n,port,p)
    edit.recompile_material(mat);save(mat)

packed=[root+texture_name]
sources=spec["surfaces"]
for row in sources:
    name=row["name"];leaf=row["asset"];src=load(leaf)
    destination=row.get("target",leaf)
    # Preserve inherited texture bindings, including the atlas donor above Starboard.
    if create:
        target=src if destination==leaf else dupe(src,destination)
        ancestors=[]
        parent=target.parent
        while isinstance(parent,u.MaterialInstanceConstant):
            ancestors.append(parent);parent=parent.parent
        master=dupe(parent,root+"M_"+name)
        add_finish(master,row["cell"])
        parent=master
        for j,old in enumerate(reversed(ancestors)):
            clone=dupe(old,root+"MI_"+name+"_Base"+str(j))
            edit.set_material_instance_parent(clone,parent);edit.update_material_instance(clone);save(clone)
            parent=clone
        edit.set_material_instance_parent(target,parent);edit.update_material_instance(target);save(target)
    mat=load(destination)
    packed.append(destination)
    chain=[]
    while isinstance(mat,u.MaterialInstanceConstant):
        mat=mat.parent; chain.append(path(mat))
    assert path(mat)==root+"M_"+name
    packed.extend(chain)
    assert edit.get_material_property_input_node(mat,prop.MP_BASE_COLOR).get_editor_property("description")=="Coating and worn contact finish"
record={}
for asset,row in spec["meshes"].items():
    mesh=load(asset);slots=[str(s.material_slot_name) for s in mesh.static_materials]
    for slot,new in row["override"].items():
        idx=slots.index(slot)
        if create:
            assert path(mesh.get_material(idx))==row["before"][slot]
            mesh.set_material(idx,load(new))
        assert path(mesh.get_material(idx))==new
    if create:save(mesh)
    triangles=sum(len(u.ProceduralMeshLibrary.get_section_from_static_mesh(mesh,0,i)[1])//3 for i in range(mesh.get_num_sections(0)))
    assert triangles==row["triangles"],(asset,triangles,row["triangles"])
    record[asset]=[triangles,slots,[path(mesh.get_material(i)) for i in range(len(slots))]]
    packed.append(asset)
(dest/(os.environ["WF_947_PHASE"]+".json")).write_text(json.dumps(dict(packages=sorted(set(packed)),meshes=record),indent=2))
