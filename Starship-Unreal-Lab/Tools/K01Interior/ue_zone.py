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
def sway_finish(root,pleats,hem_torsion=False,warp_constraint=False):
    edit=ue.MaterialEditingLibrary
    mat=library.duplicate_asset('/Game/K01HelmNative/Materials/M_Cabin_CoatBON',root+'/M_Fabric1048')
    assert mat and not edit.get_material_property_input_node(mat,ue.MaterialProperty.MP_WORLD_POSITION_OFFSET)
    def node(cls,x,y,**fields):
        n=edit.create_material_expression(mat,cls,x,y)
        for k,v in fields.items():n.set_editor_property(k,v)
        return n
    rest=node(ue.MaterialExpressionPreSkinnedPosition,-1250,1300)
    angle=node(ue.MaterialExpressionVectorParameter,-1250,1550,parameter_name='CurtainSwing',default_value=ue.LinearColor(0,0,0,0))
    pins=[]
    if pleats:
        rate=node(ue.MaterialExpressionVectorParameter,-1260,1760,parameter_name='CurtainRate',default_value=ue.LinearColor(0,0,0,0))
    inputs=['RestCM','Angles','Rate'] if pleats else ['RestCM','Angles']
    if hem_torsion:inputs.append('Fan')
    for name in inputs:
        p=ue.CustomInput()
        p.set_editor_property('input_name',name)
        pins.append(p)
    # In local ship centimetres. No displacement at or above the tie.
    bend="""
        float2 bend=Angles.xy;
    """ if not pleats else """
        float valley = clamp(arm.y/5.0,-1.,1.);
        float edge = clamp(arm.x/23.,-1.,1.);
        float lag = w * (.050 - .026*valley + .015*edge);
        float2 bend = Angles.xy * (1.0-.042*valley*w) - Rate.xy * lag;
        bend *= min(1.,.10471975/max(length(bend),1e-8));
    """
    if warp_constraint:
        bend="""
            float2 bend=Angles.xy-Rate.xy*w*.05;
            bend *= min(1.,.10471975/max(length(bend),1e-8));
        """
    twist="" if not hem_torsion else """
        // Curve the midline across the width, then rotate the pleat depth about it.
        float drop = w*w*(2.-w);
        float arc = clamp(Fan,-.2,.2) * (1.6/22.) * drop * arm.x;
        float depth = arm.y;
        float snArc, csArc;
        sincos(arc,snArc,csArc);
        float arc2=arc*arc;
        arm.xy = float2(arm.x*(1.-arc2*(1./6.-arc2/120.))-depth*snArc,
                         arm.x*arc*(.5-arc2/24.)+depth*csArc);
        float st,ct;
        sincos(clamp(Rate.z,-.22,.22)*drop,st,ct);
        arm.xy=float2(ct*arm.x-st*arm.y,st*arm.x+ct*arm.y);
    """
    preserve_length="" if not warp_constraint else """
        // Each hanging strip keeps its distance from its own place in the narrow tie.
        float2 radial=restArm.xy*float2(.58*pow(w,.75),.38*pow(w,.7));
        float2 next=radial+offset.xy;
        float hangingLength=max(0.,-restArm.z);
        offset.z=hangingLength-sqrt(max(0.,hangingLength*hangingLength+dot(radial,radial)-dot(next,next)));
    """
    if warp_constraint:twist=twist.replace('1.6/22.','1.28/22.')
    rotate=node(ue.MaterialExpressionCustom,-850,1350,inputs=pins,output_type=ue.CustomMaterialOutputType.CMOT_FLOAT3,code="""
        float3 arm = RestCM.xyz - float3(318.47,-175.405,152.3);
        float3 restArm=arm;
        float w = saturate(-arm.z / 63.749);
    """+bend+twist+"""
        float theta = length(bend);
        float3 axis = float3(bend / max(theta,1e-8),0);
        float sn,cs;
        sincos(theta * w * sqrt(w),sn,cs);
        float3 offset=(arm-restArm) + cross(axis,arm)*sn + (arm-axis*dot(axis,arm))*(cs-1);
    """+preserve_length+"return offset;")
    if pleats:assert edit.connect_material_expressions(rate,'',rotate,'Rate')
    if hem_torsion:assert edit.connect_material_expressions(rate,'A',rotate,'Fan')
    world=node(ue.MaterialExpressionTransform,-490,1350,
               transform_source_type=ue.MaterialVectorCoordTransformSource.TRANSFORMSOURCE_LOCAL,
               transform_type=ue.MaterialVectorCoordTransform.TRANSFORM_WORLD)
    for src,dst,pin in [(rest,rotate,'RestCM'),(angle,rotate,'Angles'),(rotate,world,'')]:
        assert edit.connect_material_expressions(src,'',dst,pin)
    assert edit.connect_material_property(world,'',ue.MaterialProperty.MP_WORLD_POSITION_OFFSET)
    edit.recompile_material(mat)
    assert library.save_loaded_asset(mat,False)
    mi=library.duplicate_asset(root+'/MI_Twill1036',root+'/MI_Sway1048')
    edit.set_material_instance_parent(mi,mat)
    edit.update_material_instance(mi)
    assert library.save_loaded_asset(mi,False)
    return mi

result = {}
for zone in json.loads((out/"zones.json").read_bytes()):
    folder = out / zone
    spec = json.loads((folder/"spec.json").read_bytes())
    materials = {}
    if spec['root']+'/MI_Prism1064' in spec['materials'].values():
        import sys
        sys.path.insert(0,str(Path(__file__).resolve().parent))
        from optic_material1064 import create
        create(spec['root'],'Prism1064')
        if spec['root']+'/MI_Reeded1065' in spec['materials'].values():
            create(spec['root'],'Reeded1065')
        if spec['root']+'/MI_Laminate1079' in spec['materials'].values():
            create(spec['root'],'Laminate1079')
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
    sway=sway_finish(spec['root'],spec.get('pleatResponse',False),spec.get('hemTorsion',False),spec.get('warpConstraint',False)) if spec.get('clothMotion') else None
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
            surface=materials[key]
            if sway and row['name']=='Sleep curtain' and surface.get_name()=='MI_Twill1036':
                surface=sway
            mesh.set_material(i,surface)
            slots.append(surface.get_name())
        if not library.save_loaded_asset(mesh, False):
            raise RuntimeError(mesh.get_name())
        count = mesh.get_num_triangles(0)
        bounds = mesh.get_bounding_box()
        endpoints = [[v.x, v.y, v.z] for v in (bounds.min, bounds.max)]
        error = max(abs(x-y) for pair, target in zip(endpoints, row["bounds"]) for x,y in zip(pair,target))
        if error > 0.03 or not row["triangles"]-tiny[mesh.get_name()] <= count <= row["triangles"] or mesh.get_num_tex_coords(0)<2:
            raise RuntimeError(str((row, endpoints, count, error)))
        audit.append(dict(mesh=mesh.get_name(), triangles=count, boundsErrorCm=error, slots=slots))
    if sway:assert sum(item['slots'].count('MI_Sway1048') for item in audit)==1
    result[zone] = audit
(out/"imported.json").write_text(json.dumps(result, indent=1), encoding="utf8")
