"""Fixed MAIN248 isolated NullRHI mesh/hierarchy/socket acceptance. No production writes."""
from pathlib import Path
import os,json,hashlib,traceback
import unreal as U
ROOT=Path(U.Paths.project_dir()).resolve()
assert os.environ.get('WAYFARER_TURRET248_FIXED')=='MAIN248'
assert json.loads((ROOT/'turret248-marker.json').read_text())['task']=='MAIN248'
P=json.loads((ROOT/'Input/plan.json').read_text('utf-8'));RELOAD=(ROOT/'import-result.json').exists();PH='reload' if RELOAD else 'import'
BASE='/Game/Turret248';EA=U.EditorAssetLibrary;AT=U.AssetToolsHelpers.get_asset_tools();ME=U.MaterialEditingLibrary;SM=U.get_default_object(U.StaticMeshEditorSubsystem)
R=dict(task='MAIN248',phase=PH,checks=[],meshes=[],poses=[],completed=False,gpu=False,installed=False)
def ck(n,b,d=None):R['checks'].append(dict(name=n,passed=bool(b),detail=d))
def vec(v):return U.Vector(*v)
def arr(v):return [v.x,v.y,v.z]
def err(a,b):return max(abs(x-y) for x,y in zip(a,b))
def save(a):assert EA.save_loaded_asset(a,False)
def mm(a,b):return [sum(a[i][j]*b[j] for j in range(3)) for i in range(3)]
def plus(a,b):return [x+y for x,y in zip(a,b)]
try:
    mats={}
    for n,g in [('M_K01Def_Grey',.45),('M_K01Def_Dark',.045)]:
        if not RELOAD:
            m=AT.create_asset(n,BASE+'/Materials',U.Material,U.MaterialFactoryNew());c=ME.create_material_expression(m,U.MaterialExpressionConstant3Vector);c.set_editor_property('constant',U.LinearColor(g,g,g,1));assert ME.connect_material_property(c,'',U.MaterialProperty.MP_BASE_COLOR);ME.recompile_material(m);save(m)
        mats[n]=U.load_asset(BASE+'/Materials/'+n)
        ck(n+' opaque single-sided',mats[n].get_editor_property('blend_mode')==U.BlendMode.BLEND_OPAQUE and not mats[n].get_editor_property('two_sided'))
    meshes={}
    for s in P['meshes']:
        name=s['name'];source=ROOT/'Input'/s['file'];assert hashlib.sha256(source.read_bytes()).hexdigest()==s['sha256'];path=BASE+'/Meshes/'+name
        if not RELOAD:
            opt=U.FbxImportUI()
            for k,v in dict(automated_import_should_detect_type=False,import_mesh=True,import_as_skeletal=False,import_materials=False,import_textures=False,import_animations=False,mesh_type_to_import=U.FBXImportType.FBXIT_STATIC_MESH).items():opt.set_editor_property(k,v)
            for k,v in dict(combine_meshes=False,auto_generate_collision=False,generate_lightmap_u_vs=False,convert_scene=True,convert_scene_unit=True,force_front_x_axis=False,transform_vertex_to_absolute=True,remove_degenerates=True,normal_import_method=U.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS_AND_TANGENTS,import_uniform_scale=1.0).items():opt.static_mesh_import_data.set_editor_property(k,v)
            t=U.AssetImportTask();t.filename=str(source);t.destination_path=BASE+'/Meshes';t.destination_name=name;t.automated=True;t.save=False;t.replace_existing=False;t.options=opt;t.factory=U.FbxFactory();AT.import_asset_tasks([t]);assert len(t.imported_object_paths)==1
        mesh=U.load_asset(path);assert isinstance(mesh,U.StaticMesh);meshes[s['id']]=mesh
        slots=[str(x.get_editor_property('imported_material_slot_name')) for x in mesh.static_materials]
        if not RELOAD:
            for i,n in enumerate(slots):mesh.set_material(i,mats[n])
            mesh.set_editor_property('allow_cpu_access',True)
            for mid,m in P['markers']['markers'].items():
                if m['part']!=s['id']:continue
                so=U.new_object(U.StaticMeshSocket,outer=mesh);so.set_editor_property('socket_name',mid);so.set_editor_property('relative_location',vec(m['localPositionCm']));so.set_editor_property('relative_rotation',U.MathLibrary.make_rot_from_x(vec(m['localForward'])));mesh.add_socket(so)
            save(mesh)
        b=mesh.get_bounds();bounds=[arr(b.origin-b.box_extent),arr(b.origin+b.box_extent)]
        ck(name+' cm bounds',max(err(a,b) for a,b in zip(bounds,s['bounds']))<.01,bounds)
        ck(name+' native triangle count',mesh.get_num_triangles(0)==s['triangles'],mesh.get_num_triangles(0))
        ck(name+' material slots',set(slots)==set(s['usedMaterials']) and all(mesh.get_material(i)==mats[n] for i,n in enumerate(slots)),dict(imported=slots,unusedFbxSlots=sorted(set(s['materials'])-set(slots))))
        ck(name+' no accidental collision',SM.get_simple_collision_count(mesh)==0)
        vs=[];ts=[];ns=[]
        for i in range(len(slots)):
            v,t,n,uv,ta=U.ProceduralMeshLibrary.get_section_from_static_mesh(mesh,0,i);offset=len(vs);vs.extend(arr(x) for x in v);ts.extend(int(x)+offset for x in t);ns.extend(arr(x) for x in n)
        (ROOT/(PH+'-'+name+'-render.json')).write_text(json.dumps(dict(verticesCm=vs,triangles=ts,normals=ns)),encoding='utf-8')
        R['meshes'].append(dict(id=s['id'],bounds=bounds,triangles=len(ts)//3))
    world=U.EditorLoadingAndSavingUtils.load_map(BASE+'/Assembly') if RELOAD else U.EditorLoadingAndSavingUtils.new_blank_map(False);assert world
    actors={}
    if RELOAD:
        for a in U.EditorLevelLibrary.get_all_level_actors():
            label=a.get_actor_label()
            if label.startswith('T248_'):actors[label[5:]]=a
    else:
        for site in ('T1','T2'):
            for part in P['assembly']['parts']:
                pid=part['partId'];key=site+'_'+pid;mid=pid+'_'+site if pid=='base' else pid
                a=U.EditorLevelLibrary.spawn_actor_from_class(U.StaticMeshActor,vec([0,0,0]));a.set_actor_label('T248_'+key);a.static_mesh_component.set_static_mesh(meshes[mid]);a.static_mesh_component.set_mobility(U.ComponentMobility.MOVABLE);a.static_mesh_component.set_collision_enabled(U.CollisionEnabled.NO_COLLISION);actors[key]=a
                if part['parent']:
                    a.attach_to_actor(actors[site+'_'+part['parent']],'',U.AttachmentRule.KEEP_RELATIVE,U.AttachmentRule.KEEP_RELATIVE,U.AttachmentRule.KEEP_RELATIVE,False)
                a.set_actor_relative_location(vec(part['translationCm']),False,True)
                if pid=='base':a.set_actor_location(vec(P['sites'][site]['originUeCm']),False,True)
        ck('save isolated hierarchy',U.EditorLoadingAndSavingUtils.save_map(world,BASE+'/Assembly'))
    ck('two complete five-part hierarchies',len(actors)==10)
    for pose in P['poses']:
        for site in ('T1','T2'):
            origin=P['sites'][site]['originUeCm']
            for pid in ('yaw','arm','carrier'):
                rot=U.Rotator(pitch=0,yaw=pose['yaw'],roll=0) if pid=='yaw' else U.Rotator(pitch=pose['arm'] if pid=='arm' else pose['pitch'],yaw=0,roll=0)
                actors[site+'_'+pid].set_actor_relative_rotation(rot,False,True)
            maximum=0;record=dict(site=site,pose=pose['name'],parts={},sockets={})
            for pid,expected in pose['parts'].items():
                a=actors[site+'_'+pid];got=arr(a.get_actor_location());maximum=max(maximum,err(got,plus(origin,expected['translationCm'])));record['parts'][pid]=dict(positionCm=got,rotation=arr(a.get_actor_forward_vector()))
            for mid,m in P['markers']['markers'].items():
                if m['part']=='base':continue
                expected=pose['parts'][m['part']];pos=plus(plus(mm(expected['rotationMatrix'],m['localPositionCm']),expected['translationCm']),origin);forward=mm(expected['rotationMatrix'],m['localForward']);c=actors[site+'_'+m['part']].static_mesh_component
                got=arr(c.get_socket_location(mid));d=arr(U.MathLibrary.get_forward_vector(c.get_socket_rotation(mid)));maximum=max(maximum,err(got,pos),err(d,forward));record['sockets'][mid]=dict(positionCm=got,forward=d)
            ck(site+'/'+pose['name']+' native signed hierarchy and sockets',maximum<.01,maximum);R['poses'].append(record)
    R['completed']=True
except BaseException as ex:R.update(error=str(ex),traceback=traceback.format_exc())
finally:
    R['passed']=R['completed'] and all(c['passed'] for c in R['checks']);(ROOT/(PH+'-result.json')).write_text(json.dumps(R,ensure_ascii=False,indent=2),encoding='utf-8')
print('MAIN248 '+PH+' '+str(R['passed']))
if not R['completed']:raise RuntimeError(R.get('error'))
