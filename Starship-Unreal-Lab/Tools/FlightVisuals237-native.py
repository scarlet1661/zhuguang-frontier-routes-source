"""MAIN237 native data acceptance. Candidate assets remain isolated; no renderer."""
from pathlib import Path
import os,json,hashlib,traceback,math
import unreal as U
ROOT=Path(U.Paths.project_dir()).resolve();assert os.environ.get('WAYFARER_FLIGHT237_FIXED')=='MAIN237'
assert json.loads((ROOT/'flight237-marker.json').read_text())['task']=='MAIN237'
P=json.loads((ROOT/'Input/plan.json').read_text('utf-8'));EA=U.EditorAssetLibrary;AT=U.AssetToolsHelpers.get_asset_tools();SM=U.get_default_object(U.StaticMeshEditorSubsystem)
RELOAD=(ROOT/'import-result.json').exists();PH='reload' if RELOAD else 'import';BASE='/Game/Flight237'
R=dict(task='MAIN237',phase=PH,checks=[],meshes=[],textures=[],completed=False,gpu=False,installed=False)
def ck(n,v,d=None):R['checks'].append(dict(name=n,passed=bool(v),detail=d))
def arr(v):return [v.x,v.y,v.z]
def imp(file,name,folder,options=None):
    t=U.AssetImportTask();t.filename=str(ROOT/'Input'/file);t.destination_path=BASE+'/'+folder;t.destination_name=name;t.automated=True;t.save=False;t.replace_existing=False
    if options:t.options=options;t.factory=U.FbxFactory()
    AT.import_asset_tasks([t]);return list(t.imported_object_paths)
try:
    for file,h in P['files'].items():ck('input '+file,hashlib.sha256((ROOT/'Input'/file).read_bytes()).hexdigest()==h)
    for s in P['meshes']:
        if not RELOAD:
            opt=U.FbxImportUI()
            for k,v in dict(automated_import_should_detect_type=False,import_mesh=True,import_as_skeletal=False,import_materials=False,import_textures=False,import_animations=False,mesh_type_to_import=U.FBXImportType.FBXIT_STATIC_MESH).items():opt.set_editor_property(k,v)
            for k,v in dict(combine_meshes=True,auto_generate_collision=False,generate_lightmap_u_vs=False,convert_scene=True,convert_scene_unit=True,force_front_x_axis=False,transform_vertex_to_absolute=True,remove_degenerates=True,normal_import_method=U.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS_AND_TANGENTS,vertex_color_import_option=U.VertexColorImportOption.REPLACE,import_uniform_scale=1.0).items():opt.static_mesh_import_data.set_editor_property(k,v)
            ck(s['name']+' single assembled asset',len(imp(s['file'],s['name'],'Meshes',opt))==1)
        mesh=U.load_asset(BASE+'/Meshes/'+s['name']);assert isinstance(mesh,U.StaticMesh)
        if not RELOAD:mesh.set_editor_property('allow_cpu_access',True);ck(s['name']+' save',EA.save_loaded_asset(mesh,False))
        b=mesh.get_bounds();bounds=[arr(b.origin-b.box_extent),arr(b.origin+b.box_extent)]
        ck(s['name']+' native cm bounds',max(abs(a-b) for aa,bb in zip(bounds,s['bounds']) for a,b in zip(aa,bb))<.03,bounds)
        ck(s['name']+' triangles preserved',mesh.get_num_triangles(0)==s['triangles'],mesh.get_num_triangles(0))
        ck(s['name']+' no collision generated',SM.get_simple_collision_count(mesh)==0)
        names=[str(x.get_editor_property('imported_material_slot_name')) for x in mesh.static_materials]
        ck(s['name']+' material slot identities',set(names)==set(s['materials']),names)
        sections=[]
        for i,n in enumerate(names):
            vs,ts,ns,uvs,tan=U.ProceduralMeshLibrary.get_section_from_static_mesh(mesh,0,i)
            ck(s['name']+' complete finite UV '+n,len(vs)>0 and len(vs)==len(uvs)==len(ns) and all(math.isfinite(u.x) and math.isfinite(u.y) for u in uvs))
            sections.append(dict(name=n,vertices=len(vs),triangles=len(ts)//3,uvMin=[min(u.x for u in uvs),min(u.y for u in uvs)],uvMax=[max(u.x for u in uvs),max(u.y for u in uvs)]))
        R['meshes'].append(dict(name=s['name'],bounds=bounds,triangles=mesh.get_num_triangles(0),sections=sections))
    for s in P['textures']:
        if not RELOAD:imp(s['file'],s['name'],'Textures')
        tex=U.load_asset(BASE+'/Textures/'+s['name']);assert isinstance(tex,U.Texture2D)
        compression=U.TextureCompressionSettings.TC_DEFAULT if s['srgb'] else U.TextureCompressionSettings.TC_GRAYSCALE
        if not RELOAD:
            tex.set_editor_property('srgb',s['srgb']);tex.set_editor_property('compression_settings',compression);ck(s['name']+' save',EA.save_loaded_asset(tex,False))
        ck(s['name']+' color and compression',tex.get_editor_property('srgb')==s['srgb'] and tex.get_editor_property('compression_settings')==compression)
        ck(s['name']+' dimensions',[tex.blueprint_get_size_x(),tex.blueprint_get_size_y()]==s['size'])
        R['textures'].append(dict(name=s['name'],srgb=tex.get_editor_property('srgb'),size=s['size']))
    R['completed']=True
except BaseException as ex:R.update(error=str(ex),traceback=traceback.format_exc())
finally:
    R['passed']=R['completed'] and all(c['passed'] for c in R['checks']);(ROOT/(PH+'-result.json')).write_text(json.dumps(R,ensure_ascii=False,indent=2),encoding='utf-8')
print('MAIN237 '+PH+' passed='+str(R['passed']))
if not R['completed']:raise RuntimeError(R['error'])
