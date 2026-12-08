"""Install the frozen grey-box colours by slot, verify the imported UE local geometry on reopen."""
import ast
import json
import os
from pathlib import Path
import unreal as u
src=Path(os.environ['WF_LOCKER331_PACKAGE'])
out=Path(os.environ['WF_LOCKER331_OUT'])
phase=os.environ['WF_LOCKER331_PHASE']
folder='/Game/Locker331'
lib=u.EditorAssetLibrary
edit=u.MaterialEditingLibrary
tools=u.AssetToolsHelpers.get_asset_tools()
recipe=json.loads((src/'data/kit.json').read_bytes())
# The author stored the material definitions in the generator. Read literal arguments only.
tree=ast.parse((src/'source/sp_build.py').read_text('utf-8-sig'))
colours={}
for call in ast.walk(tree):
    if isinstance(call,ast.Call) and isinstance(call.func,ast.Name) and call.func.id=='mat':
        name,rgb,rough,*metal=map(ast.literal_eval,call.args)
        colours[name]=rgb,rough,(metal or [0.])[0]
assert len(colours)==7
if phase=='create':
    lib.make_directory(folder)
    for name,(rgb,rough,metal) in colours.items():
        m=u.load_asset(folder+'/'+name) if lib.does_asset_exist(folder+'/'+name) else tools.create_asset(name,folder,u.Material,u.MaterialFactoryNew())
        edit.delete_all_material_expressions(m)
        for cls,value,k,pin in [(u.MaterialExpressionConstant3Vector,u.LinearColor(*rgb,1.),'constant',u.MaterialProperty.MP_BASE_COLOR),(u.MaterialExpressionConstant,rough,'r',u.MaterialProperty.MP_ROUGHNESS),(u.MaterialExpressionConstant,metal,'r',u.MaterialProperty.MP_METALLIC)]:
            expr=edit.create_material_expression(m,cls)
            expr.set_editor_property(k,value)
            assert edit.connect_material_property(expr,'',pin)
        edit.recompile_material(m)
        assert lib.save_loaded_asset(m,False)
report={}
for name,row in recipe['pieces'].items():
    if phase=='create':
        options=u.FbxImportUI()
        for k,v in dict(automated_import_should_detect_type=False,import_as_skeletal=False,import_materials=False,import_textures=False,mesh_type_to_import=u.FBXImportType.FBXIT_STATIC_MESH).items():options.set_editor_property(k,v)
        for k,v in dict(auto_generate_collision=False,combine_meshes=True,convert_scene=True,convert_scene_unit=True,force_front_x_axis=False,generate_lightmap_u_vs=False).items():options.static_mesh_import_data.set_editor_property(k,v)
        t=u.AssetImportTask()
        t.filename=str(src/'fbx'/(name+'.fbx')); t.destination_path=folder;t.automated=True;t.replace_existing=True;t.options=options;t.factory=u.FbxFactory()
        tools.import_asset_tasks([t]);assert len(t.imported_object_paths)==1
    mesh=u.load_asset(folder+'/'+name)
    slots=mesh.get_editor_property('static_materials')
    labels=[str(s.material_slot_name) for s in slots]
    assert sorted(labels)==sorted(row['materials']),(name,labels)
    if phase=='create':
        for i,label in enumerate(labels):mesh.set_material(i,u.load_asset(folder+'/'+label))
        assert lib.save_loaded_asset(mesh,False)
    assert all(mesh.get_material(i).get_name()==label for i,label in enumerate(labels))
    pts=[];tri=0
    for s in range(mesh.get_num_sections(0)):
        vs,ix,_,_,_=u.ProceduralMeshLibrary.get_section_from_static_mesh(mesh,0,s)
        pts.extend((v.x,v.y,v.z) for v in vs);tri+=len(ix)//3
    bounds=[list(map(min,zip(*pts))),list(map(max,zip(*pts)))]
    assert tri==row['triangles'] and max(abs(a-b) for x,y in zip(bounds,row['boundsCm']) for a,b in zip(x,y))<.02,(name,bounds,tri)
    report[name]=dict(slots=labels,triangles=tri,bounds=bounds)
(out/('assets-'+phase+'.json')).write_text(json.dumps(report,indent=2),encoding='utf8')
