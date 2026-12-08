"""Isolated import/reopen; source geometry and all three render LODs are exported."""
import json, os
from pathlib import Path
import unreal as u
L=Path(os.environ['WF602_LAB']);H=L/'Automation/Work/Release382Assets';O=L/'Automation/Evidence/Controls602/native'
C=json.loads((O.parent/'cpu.json').read_bytes());P=Path(C['package']['path']);F='/Game/Wayfarer/Inspection602/Controls'
phase=os.environ['WF602_PHASE'];assert phase in ('create','reload')
assert Path(u.Paths.project_dir()).resolve()==H.resolve() and '-nullrhi' in u.SystemLibrary.get_command_line().lower()
lib=u.EditorAssetLibrary;edit=u.MaterialEditingLibrary;tools=u.AssetToolsHelpers.get_asset_tools();sub=u.get_default_object(u.StaticMeshEditorSubsystem)
parent=u.load_asset('/Game/Wayfarer/Inspection471/C03Exterior/Materials/M_C03_Exterior')
assert isinstance(parent,u.Material)
if phase=='create':
    assert not lib.does_directory_exist(F)
    for suffix,param,compression,srgb in [('BaseColor','BaseColor',u.TextureCompressionSettings.TC_DEFAULT,True),('Normal','Normal',u.TextureCompressionSettings.TC_NORMALMAP,False),('ORM','ORM',u.TextureCompressionSettings.TC_MASKS,False)]:
        name='T_K01_EquipB_'+suffix;t=u.AssetImportTask();t.filename=str(P/'staging-p3/textures'/f'{name}.png');t.destination_path=F+'/Textures';t.destination_name=name;t.automated=True
        tools.import_asset_tasks([t]);a=u.load_asset(F+'/Textures/'+name)
        a.set_editor_property('srgb',srgb);a.set_editor_property('compression_settings',compression)
        a.set_editor_property('compression_no_alpha',True);a.set_editor_property('flip_green_channel',False)
        assert lib.save_loaded_asset(a,False)
    mi=tools.create_asset('MI_K01_EquipB',F+'/Materials',u.MaterialInstanceConstant,u.MaterialInstanceConstantFactoryNew())
    edit.set_material_instance_parent(mi,parent)
    for suffix,param in [('BaseColor','BaseColor'),('Normal','Normal'),('ORM','ORM')]:
        tex=u.load_asset(F+'/Textures/T_K01_EquipB_'+suffix);edit.set_material_instance_texture_parameter_value(mi,param,tex)
        assert edit.get_material_instance_texture_parameter_value(mi,param)==tex
    for k in ('RoughnessScale','MetallicScale'):edit.set_material_instance_scalar_parameter_value(mi,k,1.)
    edit.set_material_instance_vector_parameter_value(mi,'Tint',u.LinearColor(1,1,1,1));edit.update_material_instance(mi)
    assert lib.save_loaded_asset(mi,False)
    for pid,p in C['parts'].items():
        rows=sorted((r for r in C['mapping'] if r['partId']==pid),key=lambda r:r['lod']);old=u.load_asset(p['nativeAsset'])
        assert isinstance(old,u.StaticMesh)
        opt=u.FbxImportUI()
        for k,v in dict(automated_import_should_detect_type=False,import_as_skeletal=False,import_materials=False,import_textures=False,mesh_type_to_import=u.FBXImportType.FBXIT_STATIC_MESH).items():opt.set_editor_property(k,v)
        for k,v in dict(combine_meshes=False,auto_generate_collision=False,generate_lightmap_u_vs=False,import_uniform_scale=1.,convert_scene=True,convert_scene_unit=True,force_front_x_axis=False,transform_vertex_to_absolute=True,remove_degenerates=False,normal_import_method=u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS).items():opt.static_mesh_import_data.set_editor_property(k,v)
        t=u.AssetImportTask();t.filename=str(P/rows[0]['fbx']);t.destination_path=F+'/Meshes';t.destination_name=pid;t.automated=True;t.options=opt;t.factory=u.FbxFactory()
        tools.import_asset_tasks([t]);m=u.load_asset(F+'/Meshes/'+pid);assert isinstance(m,u.StaticMesh)
        m.set_editor_property('allow_cpu_access',True)
        for lod in (1,2):assert sub.import_lod(m,lod,str(P/rows[lod]['fbx']))==lod
        assert len(m.static_materials)==1; m.set_material(0,mi);sub.remove_collisions(m)
        m.get_editor_property('body_setup').set_editor_property('collision_trace_flag',old.get_editor_property('body_setup').get_editor_property('collision_trace_flag'))
        for lod in range(3):
            bs=sub.get_lod_build_settings(m,lod);bs.recompute_normals=False;bs.recompute_tangents=True
            bs.use_full_precision_u_vs=True;sub.set_lod_build_settings(m,lod,bs)
        # Common screen-space thresholds; no forced LOD on the production component.
        # Size-scaled thresholds retain fine clamps at seated viewing distance.
        # Approximate 6m/12m at 76-degree horizontal FOV, not a validated distance claim.
        radius=m.get_bounds().sphere_radius;threshold=min(.9,radius*2.27545179/600.)
        assert sub.set_lod_screen_sizes(m,[1.,threshold,threshold*.5]);assert lib.save_loaded_asset(m,False)

mi=u.load_asset(F+'/Materials/MI_K01_EquipB');assert mi.parent==parent
textures={}
for suffix,param,comp,srgb in [('BaseColor','BaseColor',u.TextureCompressionSettings.TC_DEFAULT,True),('Normal','Normal',u.TextureCompressionSettings.TC_NORMALMAP,False),('ORM','ORM',u.TextureCompressionSettings.TC_MASKS,False)]:
    a=u.load_asset(F+'/Textures/T_K01_EquipB_'+suffix)
    assert edit.get_material_instance_texture_parameter_value(mi,param)==a and a.srgb==srgb and a.compression_settings==comp and not a.flip_green_channel
    assert a.blueprint_get_size_x()==a.blueprint_get_size_y()==2048
    textures[suffix]=dict(path=a.get_path_name(),srgb=a.srgb,compression=str(a.compression_settings))
meshes={}
for pid,p in C['parts'].items():
    old=u.load_asset(p['nativeAsset']);m=u.load_asset(F+'/Meshes/'+pid)
    assert m.get_num_lods()==3 and [str(s.get_editor_property('imported_material_slot_name')) for s in m.static_materials]==['MI_K01_EquipB']
    assert m.get_material(0)==mi and len(m.static_materials)==1
    agg=m.get_editor_property('body_setup').get_editor_property('agg_geom')
    assert not any(len(agg.get_editor_property(k)) for k in ('box_elems','sphere_elems','sphyl_elems','convex_elems'))
    item=dict(path=m.get_path_name(),material=mi.get_path_name(),screenSizes=list(sub.get_lod_screen_sizes(m)),noCollision=True,lods=[])
    for label,mesh,lods in [('old',old,[0]),('candidate',m,range(3))]:
        for lod in lods:
            sections=[]
            for i in range(mesh.get_num_sections(lod)):
                vs,ix,ns,uv,ts=u.ProceduralMeshLibrary.get_section_from_static_mesh(mesh,lod,i)
                sections.append(dict(positions=[[v.x,v.y,v.z] for v in vs],indices=list(ix),normals=[[v.x,v.y,v.z] for v in ns],uv0=[[v.x,v.y] for v in uv],tangentX=[[t.tangent_x.x,t.tangent_x.y,t.tangent_x.z] for t in ts],flipTangentY=[t.flip_tangent_y for t in ts]))
            count=sum(len(s['indices'])//3 for s in sections)
            target=p['triangles'] if label=='old' else next(r['triangles'] for r in C['mapping'] if r['partId']==pid and r['lod']==lod)
            assert count==target,(pid,label,lod,count,target)
            if label=='candidate':
                assert sub.get_num_uv_channels(mesh,lod)==2
                bs=sub.get_lod_build_settings(mesh,lod);assert not bs.recompute_normals and bs.recompute_tangents and bs.use_full_precision_u_vs
            item['lods'].append(dict(kind=label,lod=lod,triangles=count,sections=sections))
    meshes[pid]=item
(O/(phase+'.json')).write_bytes((json.dumps(dict(passed=True,phase=phase,meshes=meshes,textures=textures,installed=False,gpuVerified=False))+'\n').encode())
