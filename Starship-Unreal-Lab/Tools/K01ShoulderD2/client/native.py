"""Unreal commandlet for the two private D2 shoulder meshes and two UV0 materials."""
from pathlib import Path
import json
import os
import unreal as u

LAB=Path(os.environ['WF_D2_LAB'])
OUT=Path(os.environ.get('WF_D2_RUN_OUT',LAB/'Automation/Evidence/K01ShoulderD2Client'))
SOURCE=LAB/'Tools/K01ShoulderD2'
GEOMETRY=Path(os.environ['WF_D2_GEOMETRY'])
FOLDER='/Game/K01ShoulderD2'
PHASE=os.environ['WF_K01_D2']
assert Path(u.Paths.project_dir()).resolve()==(LAB/'Automation/Work/Release382Assets').resolve()
assert '-nullrhi' in u.SystemLibrary.get_command_line().lower()
lib=u.EditorAssetLibrary
edit=u.MaterialEditingLibrary
tools=u.AssetToolsHelpers.get_asset_tools()
sub=u.get_default_object(u.StaticMeshEditorSubsystem)


def task(src,folder,name):
    inst=u.AssetImportTask()
    inst.filename=str(src)
    inst.destination_path=FOLDER+'/'+folder
    inst.destination_name=name
    inst.automated=True
    inst.save=False
    inst.replace_existing=True
    return inst


def save(asset):
    assert lib.save_loaded_asset(asset,False),asset.get_name()


def materials():
    parent=lib.load_asset('/Game/Wayfarer/Inspection471/C03Exterior/Materials/M_C03_Exterior')
    assert parent
    create=PHASE=='import' and os.getenv('WF_D2_KEEP_MATERIALS')!='1'
    result={}
    for style in ('Cheek','Liner'):
        name='MI_K01_D2_'+style
        mi=lib.load_asset(FOLDER+'/Materials/'+name) if lib.does_asset_exist(FOLDER+'/Materials/'+name) else None
        if create:
            mi=mi or tools.create_asset(name,FOLDER+'/Materials',u.MaterialInstanceConstant,u.MaterialInstanceConstantFactoryNew())
            edit.set_material_instance_parent(mi,parent)
            edit.set_material_instance_vector_parameter_value(mi,'Tint',u.LinearColor(1,1,1,1))
            for p in ('RoughnessScale','MetallicScale','NormalStrength'):
                edit.set_material_instance_scalar_parameter_value(mi,p,1.)
        for suffix,param,compression in [('BC','BaseColor','TC_DEFAULT'),('N','Normal','TC_NORMALMAP'),('ORM','ORM','TC_MASKS')]:
            label='T_K01_D2_'+style+'_'+suffix
            if create:
                entry=task(Path(os.environ.get('WF_D2_TEXTURES',SOURCE/'textures'))/(label+'.png'),'Textures',label)
                tools.import_asset_tasks([entry]);assert len(entry.imported_object_paths)==1
                tex=lib.load_asset(FOLDER+'/Textures/'+label)
                tex.set_editor_property('compression_settings',getattr(u.TextureCompressionSettings,compression))
                tex.set_editor_property('srgb',suffix=='BC')
                tex.set_editor_property('flip_green_channel',False)
                tex.set_editor_property('compression_no_alpha',True)
                tex.set_editor_property('lod_group',u.TextureGroup.TEXTUREGROUP_WORLD_NORMAL_MAP if suffix=='N' else u.TextureGroup.TEXTUREGROUP_WORLD)
                tex.set_editor_property('mip_gen_settings',u.TextureMipGenSettings.TMGS_FROM_TEXTURE_GROUP)
                save(tex)
                edit.set_material_instance_texture_parameter_value(mi,param,tex)
            assert edit.get_material_instance_texture_parameter_value(mi,param).get_name()==label
        if create:
            edit.update_material_instance(mi);save(mi)
        assert mi.parent==parent
        result['K01_D2_'+style]=mi
    legacy=lib.load_asset('/Game/Exterior408/Materials/MI_K01Port')
    assert legacy
    result.update(mat_0237=legacy,mat_0239=legacy)
    return result


binding=materials()
design=json.loads((GEOMETRY/'geometry.json').read_bytes())['parts']
report={}
for name in ['part_02478','part_02479']:
    if PHASE=='import':
        entry=task(GEOMETRY/'fbx'/(name+'.fbx'),'Meshes',name)
        opts=u.FbxImportUI()
        opts.automated_import_should_detect_type=False
        opts.import_materials=opts.import_textures=opts.import_as_skeletal=False
        opts.mesh_type_to_import=u.FBXImportType.FBXIT_STATIC_MESH
        data=opts.static_mesh_import_data
        data.combine_meshes=data.convert_scene=data.convert_scene_unit=data.transform_vertex_to_absolute=True
        data.generate_lightmap_u_vs=data.auto_generate_collision=data.remove_degenerates=False
        data.normal_import_method=u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS
        entry.options=opts;entry.factory=u.FbxFactory()
        tools.import_asset_tasks([entry]);assert len(entry.imported_object_paths)==1
    mesh=lib.load_asset(FOLDER+'/Meshes/'+name)
    actual=[str(s.get_editor_property('imported_material_slot_name')) for s in mesh.static_materials]
    assert set(actual)==set(binding),(name,actual)
    if PHASE=='import':
        mesh.set_editor_property('allow_cpu_access',True)
        for i,slot in enumerate(actual):mesh.set_material(i,binding[slot])
        save(mesh)
    assert all(mesh.get_material(i)==binding[slot] for i,slot in enumerate(actual))
    assert sub.get_simple_collision_count(mesh)==0 and mesh.get_num_sections(0)==4
    tris=[]
    for i in range(mesh.get_num_sections(0)):
        _,indices,*_=u.ProceduralMeshLibrary.get_section_from_static_mesh(mesh,0,i)
        assert len(indices)>0
        tris.append(len(indices)//3)
    bounds=mesh.get_bounds()
    assert sum(tris)==design[name]['triangles'],(name,tris,design[name]['triangles'])
    assert sub.get_num_uv_channels(mesh,0)==len(design[name]['UVLayers'])
    center=[bounds.origin.x,bounds.origin.y,bounds.origin.z]
    extent=[bounds.box_extent.x,bounds.box_extent.y,bounds.box_extent.z]
    for end,sign in zip(design[name]['boundsLocalCm'],(-1,1)):
        assert max(abs(c+sign*r-q) for c,r,q in zip(center,extent,end))<.1,(name,center,extent,end)
    report[name]=dict(slots=actual,bindings=[binding[s].get_path_name() for s in actual],triangles=tris,
                      localBounds=[[round(v.x,3),round(v.y,3),round(v.z,3)] for v in (bounds.origin,bounds.box_extent)],
                      uvCount=sub.get_num_uv_channels(mesh,0),simpleCollision=0)
(OUT/(PHASE+'.json')).write_text(json.dumps(report,indent=2),encoding='utf8')
