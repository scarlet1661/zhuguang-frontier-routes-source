"""Native LOD/material assembly, reopen and immutable geometry export for placement."""
import json,os,traceback
from pathlib import Path
import unreal as u
lab=Path(os.environ['WF402_LAB']);out=Path(os.environ['WF402_OUT']);phase=os.environ['WF402_PHASE'];new=phase=='create'
pkg=lab.parent/'Starship-Interior/artifacts/gameplay-art/ART-GP-012-service-tools-v1/staging-p0'
mapping=json.loads((pkg.parent/'prep-mount-main400/mapping/gp012-unreal-mapping.json').read_bytes())
folder='/Game/Tools402';ea=u.EditorAssetLibrary;at=u.AssetToolsHelpers.get_asset_tools();me=u.MaterialEditingLibrary;sm=u.get_default_object(u.StaticMeshEditorSubsystem)
r=dict(phase=phase,checks=[],meshes=[],textures=[],passed=False,installed=False)
def ck(n,b,d=None):
    r['checks'].append(dict(name=n,passed=bool(b),detail=d))
    assert b,n
def save(obj):assert ea.save_loaded_asset(obj,False)
def vec(v):return [v.x,v.y,v.z]
def imp(path,dest,name,mesh=False):
    t=u.AssetImportTask();t.filename=str(path);t.destination_path=dest;t.destination_name=name;t.automated=True;t.replace_existing=False
    if mesh:
        ui=u.FbxImportUI()
        for k,v in dict(automated_import_should_detect_type=False,import_as_skeletal=False,import_materials=False,import_textures=False,mesh_type_to_import=u.FBXImportType.FBXIT_STATIC_MESH).items():ui.set_editor_property(k,v)
        for k,v in dict(auto_generate_collision=False,combine_meshes=True,convert_scene=True,convert_scene_unit=True,force_front_x_axis=False,generate_lightmap_u_vs=False,remove_degenerates=True,import_uniform_scale=1.,normal_import_method=u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS_AND_TANGENTS).items():ui.static_mesh_import_data.set_editor_property(k,v)
        t.options=ui;t.factory=u.FbxFactory()
    at.import_asset_tasks([t]);assert len(t.imported_object_paths)==1
    return u.load_asset(t.imported_object_paths[0])
try:
    tex={}
    for row in mapping['textures']:
        key=row['map'];name=Path(row['path']).stem;p=folder+'/'+name
        obj=imp(pkg/row['path'],folder,name) if new and not ea.does_asset_exist(p) else u.load_asset(p)
        comp={'BaseColor':u.TextureCompressionSettings.TC_DEFAULT,'Normal':u.TextureCompressionSettings.TC_NORMALMAP,'ORM':u.TextureCompressionSettings.TC_MASKS}[key]
        if new:
            obj.set_editor_property('srgb',key=='BaseColor');obj.set_editor_property('compression_settings',comp)
            if key=='Normal':obj.set_editor_property('flip_green_channel',False)
            save(obj)
        ck(key+' native color/compression',obj.srgb==(key=='BaseColor') and obj.compression_settings==comp)
        if key=='Normal':ck('DirectX normal unflipped',not obj.flip_green_channel)
        r['textures'].append(dict(asset=obj.get_path_name(),sRGB=obj.srgb,compression=str(comp)));tex[key]=obj
    mats={}
    for slot in ['M_ServiceTools_Shell','M_ServiceTools_Detail']:
        path=folder+'/'+slot
        if new and not ea.does_asset_exist(path):
            m=at.create_asset(slot,folder,u.Material,u.MaterialFactoryNew());m.set_editor_property('two_sided',False)
            for key,props in [('BaseColor',[('RGB',u.MaterialProperty.MP_BASE_COLOR)]),('Normal',[('RGB',u.MaterialProperty.MP_NORMAL)]),('ORM',[('R',u.MaterialProperty.MP_AMBIENT_OCCLUSION),('G',u.MaterialProperty.MP_ROUGHNESS),('B',u.MaterialProperty.MP_METALLIC)])]:
                n=me.create_material_expression(m,u.MaterialExpressionTextureSample);n.texture=tex[key]
                n.sampler_type={'BaseColor':u.MaterialSamplerType.SAMPLERTYPE_COLOR,'Normal':u.MaterialSamplerType.SAMPLERTYPE_NORMAL,'ORM':u.MaterialSamplerType.SAMPLERTYPE_MASKS}[key]
                for pin,prop in props:assert me.connect_material_property(n,pin,prop)
            me.recompile_material(m);save(m)
        mats[slot]=u.load_asset(path);ck(slot+' opaque single sided',mats[slot].blend_mode==u.BlendMode.BLEND_OPAQUE and not mats[slot].get_editor_property('two_sided'))
    for spec in mapping['meshes']:
        name=spec['ueStaticMesh'];p=folder+'/'+name
        if new and not ea.does_asset_exist(p):
            m=imp(pkg/spec['lods'][0]['path'],folder,name,True)
            for lod in (1,2):
                src=imp(pkg/spec['lods'][lod]['path'],'/Game/Tools402Sources',name+'_LOD'+str(lod),True)
                ck(name+' append LOD '+str(lod),sm.set_lod_from_static_mesh(m,lod,src,0,True)==lod)
            m.set_editor_property('allow_cpu_access',True)
            for i,s in enumerate(m.static_materials):m.set_material(i,mats[str(s.material_slot_name)])
            sm.set_lod_screen_sizes(m,[1.,.25,.1]);save(m)
        m=u.load_asset(p);ck(name+' three native LODs',sm.get_lod_count(m)==3)
        agg=m.get_editor_property('body_setup').get_editor_property('agg_geom');ck(name+' no simple collision',not any(len(agg.get_editor_property(k)) for k in ['box_elems','sphere_elems','sphyl_elems','convex_elems']))
        row=dict(asset=m.get_path_name(),part=spec['part'],slots=[str(s.material_slot_name) for s in m.static_materials],lods=[])
        for lod in range(3):
            geometry=dict(positions=[],indices=[],normals=[],uv0=[],sections=[])
            for section in range(m.get_num_sections(lod)):
                vs,ix,ns,uv,ts=u.ProceduralMeshLibrary.get_section_from_static_mesh(m,lod,section);offset=len(geometry['positions'])
                geometry['positions'].extend(vec(v) for v in vs);geometry['indices'].extend(i+offset for i in ix);geometry['normals'].extend(vec(v) for v in ns);geometry['uv0'].extend([v.x,v.y] for v in uv)
                slot=sm.get_lod_material_slot(m,lod,section);mat=m.get_material(slot)
                ck(name+str(lod)+' slot '+str(section),mat and mat.get_name() in spec['slotsUsed'])
                geometry['sections'].append(dict(slot=row['slots'][slot],triangles=len(ix)//3))
            count=len(geometry['indices'])//3;ck(name+str(lod)+' triangles',count==spec['lods'][lod]['triangles'],count)
            mn=[min(v[a] for v in geometry['positions']) for a in range(3)];mx=[max(v[a] for v in geometry['positions']) for a in range(3)]
            want=spec['lods'][lod]['boundsUE'];err=max(abs(v-w) for a,b in zip([mn,mx],want) for v,w in zip(a,b))
            ck(name+str(lod)+' centimeter bounds',err<.001,err)
            if phase=='reload':(out/(name+'_LOD'+str(lod)+'.json')).write_text(json.dumps(geometry),'utf8')
            row['lods'].append(dict(lod=lod,triangles=count,bounds=[mn,mx],sections=geometry['sections']))
        r['meshes'].append(row)
    r['passed']=True
except BaseException as e:r.update(error=str(e),traceback=traceback.format_exc())
finally:(out/(phase+'.json')).write_text(json.dumps(r,ensure_ascii=False,indent=2),'utf8')
if not r['passed']:raise RuntimeError(r.get('error'))
