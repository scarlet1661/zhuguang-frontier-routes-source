"""Fixed GP002 read-only import/reopen in the isolated MAIN380 asset project."""
import json, os
from pathlib import Path
import unreal as u
root=Path(os.environ['WF380_SOURCE']); out=Path(os.environ['WF380_OUT'])
phase=os.environ['WF380_PHASE']; folder='/Game/Cargo380'
lib=u.EditorAssetLibrary; edit=u.MaterialEditingLibrary; tools=u.AssetToolsHelpers.get_asset_tools()
if phase=='create':
    lib.make_directory(folder)
    t=u.AssetImportTask();t.filename=str(root/'textures/T_CargoLabel_Atlas_BC.png');t.destination_path=folder;t.automated=True;t.replace_existing=True;t.save=True
    tools.import_asset_tasks([t]);assert len(t.imported_object_paths)==1
    tex=u.load_asset(folder+'/T_CargoLabel_Atlas_BC')
    for k,v in dict(srgb=True,compression_settings=u.TextureCompressionSettings.TC_DEFAULT,compression_no_alpha=True,mip_gen_settings=u.TextureMipGenSettings.TMGS_SIMPLE_AVERAGE,lod_bias=0,virtual_texture_streaming=False,address_x=u.TextureAddress.TA_CLAMP,address_y=u.TextureAddress.TA_CLAMP).items():tex.set_editor_property(k,v)
    lib.save_loaded_asset(tex,False)
    mat=tools.create_asset('M_CargoLabel',folder,u.Material,u.MaterialFactoryNew())
    mat.set_editor_property('two_sided',False);mat.set_editor_property('blend_mode',u.BlendMode.BLEND_OPAQUE)
    def node(cls,**props):
        n=edit.create_material_expression(mat,cls)
        for k,v in props.items():n.set_editor_property(k,v)
        return n
    scalars=[node(u.MaterialExpressionScalarParameter,parameter_name='CellUV'+str(i),default_value=float(i>=2),use_custom_primitive_data=True,primitive_data_index=i) for i in range(4)]
    lo=node(u.MaterialExpressionAppendVector);hi=node(u.MaterialExpressionAppendVector)
    for i,n in enumerate(scalars):assert edit.connect_material_expressions(n,'',lo if i<2 else hi,'A' if i%2==0 else 'B')
    uv=node(u.MaterialExpressionTextureCoordinate); sub=node(u.MaterialExpressionSubtract);mul=node(u.MaterialExpressionMultiply);add=node(u.MaterialExpressionAdd)
    sample=node(u.MaterialExpressionTextureSample,texture=tex)
    for a,ap,b,bp in [(hi,'',sub,'A'),(lo,'',sub,'B'),(uv,'',mul,'A'),(sub,'',mul,'B'),(lo,'',add,'A'),(mul,'',add,'B'),(add,'',sample,'UVs')]:assert edit.connect_material_expressions(a,ap,b,bp),(a.get_class().get_name(),b.get_class().get_name(),bp)
    assert edit.connect_material_property(sample,'RGB',u.MaterialProperty.MP_BASE_COLOR)
    for value,pin in [(.62,u.MaterialProperty.MP_ROUGHNESS),(0,u.MaterialProperty.MP_METALLIC),(.5,u.MaterialProperty.MP_SPECULAR)]:
        n=node(u.MaterialExpressionConstant,r=value);assert edit.connect_material_property(n,'',pin)
    edit.recompile_material(mat);lib.save_loaded_asset(mat,False)
    mi=tools.create_asset('MI_CargoLabel_Graphic',folder,u.MaterialInstanceConstant,u.MaterialInstanceConstantFactoryNew());edit.set_material_instance_parent(mi,mat);lib.save_loaded_asset(mi,False)
report={'phase':phase,'meshes':[],'passed':False}
for layout,w,h in [('P2',26,9),('P3',30,20)]:
    name='SM_CargoLabel_'+layout
    if phase=='create':
        ui=u.FbxImportUI()
        for k,v in dict(automated_import_should_detect_type=False,import_as_skeletal=False,import_materials=False,import_textures=False,mesh_type_to_import=u.FBXImportType.FBXIT_STATIC_MESH).items():ui.set_editor_property(k,v)
        for k,v in dict(auto_generate_collision=False,combine_meshes=True,convert_scene=True,convert_scene_unit=True,force_front_x_axis=False,generate_lightmap_u_vs=False).items():ui.static_mesh_import_data.set_editor_property(k,v)
        t=u.AssetImportTask();t.filename=str(root/'fbx'/(name+'.fbx'));t.destination_path=folder;t.automated=True;t.replace_existing=False;t.options=ui;t.factory=u.FbxFactory()
        tools.import_asset_tasks([t]);assert len(t.imported_object_paths)==1
    mesh=u.load_asset(folder+'/'+name); slots=mesh.get_editor_property('static_materials')
    assert [str(x.material_slot_name) for x in slots]==['MI_CargoLabel_Graphic']
    if phase=='create':
        mesh.set_material(0,u.load_asset(folder+'/MI_CargoLabel_Graphic'));mesh.set_editor_property('allow_cpu_access',True);lib.save_loaded_asset(mesh,False)
    assert mesh.get_material(0).get_name()=='MI_CargoLabel_Graphic'
    vs,ix,ns,uv,ts=u.ProceduralMeshLibrary.get_section_from_static_mesh(mesh,0,0)
    pts=[(v.x,v.y,v.z) for v in vs]; bounds=[list(map(min,zip(*pts))),list(map(max,zip(*pts)))]
    expected=[[0,-w/2,-h/2],[0,w/2,h/2]]
    assert len(ix)==6 and max(abs(a-b) for x,y in zip(bounds,expected) for a,b in zip(x,y))<.001,(name,bounds)
    assert all(n.x>.9999 for n in ns),(name,[(n.x,n.y,n.z) for n in ns])
    # Viewer-right is -Y; imported FBX UVs must run top-left to bottom-right.
    assert max(abs(t.x-(.5-v.y/w))+abs(t.y-(.5-v.z/h)) for v,t in zip(vs,uv))<.0001
    body=mesh.get_editor_property('body_setup');agg=body.get_editor_property('agg_geom')
    counts={k:len(agg.get_editor_property(k)) for k in ['box_elems','sphere_elems','sphyl_elems','convex_elems']}
    assert not any(counts.values()),counts
    report['meshes'].append(dict(name=name,triangles=2,bounds=bounds,normal='+X',uvVerified=True,collision=counts,slots=['MI_CargoLabel_Graphic']))
tex=u.load_asset(folder+'/T_CargoLabel_Atlas_BC')
assert tex.blueprint_get_size_x()==2048 and tex.blueprint_get_size_y()==2048 and tex.get_editor_property('srgb')
assert tex.get_editor_property('mip_gen_settings')==u.TextureMipGenSettings.TMGS_SIMPLE_AVERAGE
report.update(passed=True,texture={'size':[2048,2048],'sRGB':True,'mips':'SimpleAverage','opaque':True},customPrimitiveData=[0,1,2,3])
(out/(phase+'.json')).write_text(json.dumps(report,indent=2),encoding='utf8')
