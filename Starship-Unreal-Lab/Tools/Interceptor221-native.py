"""MAIN221 fixed isolated NullRHI native assembly and physics-query validation."""
from pathlib import Path
import os,json,hashlib,traceback,math
import unreal as U
ROOT=Path(U.Paths.project_dir()).resolve();TASK='MAIN221'
assert os.environ.get('WAYFARER_INTERCEPTOR221_FIXED')==TASK
assert json.loads((ROOT/'interceptor221-marker.json').read_text())['task']==TASK
P=json.loads((ROOT/'Input/plan.json').read_text('utf-8'));RELOAD=(ROOT/'import-result.json').exists()
PH='reload' if RELOAD else 'import';BASE='/Game/Interceptor221';EA=U.EditorAssetLibrary;AT=U.AssetToolsHelpers.get_asset_tools();ME=U.MaterialEditingLibrary
SM=U.get_default_object(U.StaticMeshEditorSubsystem)
R=dict(task=TASK,phase=PH,checks=[],meshes=[],sockets=[],physics=[],gpu=False,installed=False,completed=False)
def ck(n,b,d=None):R['checks'].append(dict(name=n,passed=bool(b),detail=d))
def vec(v):return U.Vector(*v)
def arr(v):return [v.x,v.y,v.z]
def save(a):assert EA.save_loaded_asset(a,False)
def add(a,b):return [x+y for x,y in zip(a,b)]
def mul(a,s):return [x*s for x in a]
def error(a,b):return max(abs(x-y) for x,y in zip(a,b))
try:
    mats={}
    for n,g in [('M_GP007_Grey_Hull',.45),('M_GP007_Grey_Metal',.22),('M_GP007_Grey_Dark',.045)]:
        path=BASE+'/Materials/'+n
        if not RELOAD:
            m=AT.create_asset(n,BASE+'/Materials',U.Material,U.MaterialFactoryNew())
            c=ME.create_material_expression(m,U.MaterialExpressionConstant3Vector);c.set_editor_property('constant',U.LinearColor(g,g,g,1))
            assert ME.connect_material_property(c,'',U.MaterialProperty.MP_BASE_COLOR)
            r=ME.create_material_expression(m,U.MaterialExpressionConstant);r.set_editor_property('r',.65);assert ME.connect_material_property(r,'',U.MaterialProperty.MP_ROUGHNESS)
            ME.recompile_material(m);save(m)
        mats[n]=U.load_asset(path);ck(n+' opaque single sided',not mats[n].get_editor_property('two_sided') and mats[n].get_editor_property('blend_mode')==U.BlendMode.BLEND_OPAQUE)
    meshes={};markers=P['markers']['markers']
    for s in P['meshes']:
        name=s['name'];path=BASE+'/Meshes/'+name;source=ROOT/'Input'/s['file']
        assert hashlib.sha256(source.read_bytes()).hexdigest()==s['sha256']
        if not RELOAD:
            opt=U.FbxImportUI()
            for k,v in dict(automated_import_should_detect_type=False,import_mesh=True,import_as_skeletal=False,import_materials=False,import_textures=False,import_animations=False,mesh_type_to_import=U.FBXImportType.FBXIT_STATIC_MESH).items():opt.set_editor_property(k,v)
            for k,v in dict(combine_meshes=False,auto_generate_collision=False,generate_lightmap_u_vs=False,convert_scene=True,convert_scene_unit=True,force_front_x_axis=False,transform_vertex_to_absolute=True,remove_degenerates=True,normal_import_method=U.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS_AND_TANGENTS,import_uniform_scale=1.0).items():opt.static_mesh_import_data.set_editor_property(k,v)
            t=U.AssetImportTask();t.filename=str(source);t.destination_path=BASE+'/Meshes';t.destination_name=name;t.automated=True;t.save=False;t.replace_existing=False;t.options=opt;t.factory=U.FbxFactory();AT.import_asset_tasks([t]);assert len(t.imported_object_paths)==1
        mesh=U.load_asset(path);assert isinstance(mesh,U.StaticMesh);meshes[s['id']]=mesh
        slotnames=[str(x.get_editor_property('imported_material_slot_name')) for x in mesh.static_materials]
        if not RELOAD:
            for i,n in enumerate(slotnames):mesh.set_material(i,mats[n])
            mesh.set_editor_property('allow_cpu_access',True)
            for n,m in markers.items():
                if m['component']!=s['id']:continue
                socket=U.new_object(U.StaticMeshSocket,outer=mesh);socket.set_editor_property('socket_name',n);socket.set_editor_property('relative_location',vec(m['localToComponentCm']));socket.set_editor_property('relative_rotation',U.MathLibrary.make_rot_from_x(vec(m['forward'])));mesh.add_socket(socket)
            save(mesh)
        b=mesh.get_bounds();bounds=[arr(b.origin-b.box_extent),arr(b.origin+b.box_extent)];be=max(error(a,b) for a,b in zip(bounds,s['bounds']))
        ck(name+' native cm bounds',be<.01,be);ck(name+' triangles',mesh.get_num_triangles(0)==s['triangles'],mesh.get_num_triangles(0));ck(name+' no invented collisions',SM.get_simple_collision_count(mesh)==0)
        ck(name+' slots',set(slotnames)==set(P['assembly']['components'][s['id']]['materials']) and all(mesh.get_material(i)==mats[n] for i,n in enumerate(slotnames)),slotnames)
        vs=[];ts=[];ns=[];sections=[]
        for i,n in enumerate(slotnames):
            v,t,normal,uv,tangent=U.ProceduralMeshLibrary.get_section_from_static_mesh(mesh,0,i);offset=len(vs);vs.extend(arr(x) for x in v);ns.extend(arr(x) for x in normal);ts.extend(int(x)+offset for x in t);sections.append(dict(material=n,triangles=len(t)//3))
        ck(name+' complete buffers',len(ts)==s['triangles']*3 and len(vs)==len(ns))
        (ROOT/(PH+'-'+name+'-render.json')).write_text(json.dumps(dict(verticesCm=vs,triangles=ts,normals=ns,sections=sections)),encoding='utf-8')
        R['meshes'].append(dict(id=s['id'],bounds=bounds,boundsErrorCm=be,triangles=mesh.get_num_triangles(0),sections=sections))
    # Actual editor physics scene, saved solely into the disposable candidate host.
    W=U.EditorLoadingAndSavingUtils.load_map(BASE+'/Assembly') if RELOAD else U.EditorLoadingAndSavingUtils.new_blank_map(False)
    assert W
    actors={};colliders={}
    if RELOAD:
        for a in U.EditorLevelLibrary.get_all_level_actors():
            label=a.get_actor_label()
            if label.startswith('GP221_mesh_'):actors[label[len('GP221_mesh_'):]]=a
            if label.startswith('GP221_box_'):colliders[label[len('GP221_box_'):]]=a
    else:
        for s in P['meshes']:
            a=U.EditorLevelLibrary.spawn_actor_from_class(U.StaticMeshActor,vec(s['translationCm']));a.set_actor_label('GP221_mesh_'+s['id']);c=a.static_mesh_component;c.set_static_mesh(meshes[s['id']]);c.set_collision_enabled(U.CollisionEnabled.NO_COLLISION);actors[s['id']]=a
        for b in P['collision']['boxes']:
            q=U.Quat(*b['rotationQuatXYZW']);a=U.EditorLevelLibrary.spawn_actor_from_class(U.TriggerBox,vec(b['centreCm']),q.rotator());a.set_actor_label('GP221_box_'+b['id']);c=a.get_component_by_class(U.BoxComponent);c.set_box_extent(vec(b['halfExtentCm']),True);c.set_collision_profile_name('BlockAll');c.set_collision_enabled(U.CollisionEnabled.QUERY_AND_PHYSICS);colliders[b['id']]=a
        ck('save candidate assembly',U.EditorLoadingAndSavingUtils.save_map(W,BASE+'/Assembly'))
    ck('12 assembled meshes and 16 physical boxes',len(actors)==12 and len(colliders)==16)
    for s in P['meshes']:ck(s['id']+' actual actor translation',error(arr(actors[s['id']].get_actor_location()),s['translationCm'])<.001)
    for n,m in markers.items():
        c=actors[m['component']].static_mesh_component;pos=c.get_socket_location(n);rot=c.get_socket_rotation(n);direction=U.MathLibrary.get_forward_vector(rot)
        ck(n+' native socket world position',error(arr(pos),m['positionCm'])<.01,arr(pos));ck(n+' native socket direction',error(arr(direction),m['forward'])<1e-6,arr(direction));R['sockets'].append(dict(name=n,worldCm=arr(pos),forward=arr(direction)))
    for b in P['collision']['boxes']:
        a=colliders[b['id']];c=a.get_component_by_class(U.BoxComponent);ignored=[v for k,v in colliders.items() if k!=b['id']]
        ck(b['id']+' native extent',error(arr(c.get_unscaled_box_extent()),b['halfExtentCm'])<.001)
        for idx,axis in enumerate(('x','y','z')):
            d=b['axes'][axis];dist=b['halfExtentCm'][idx]+50;start=add(b['centreCm'],mul(d,-dist));end=add(b['centreCm'],mul(d,dist))
            hit=U.SystemLibrary.line_trace_single(W,vec(start),vec(end),U.TraceTypeQuery.TRACE_TYPE_QUERY1,False,ignored,U.DrawDebugTrace.NONE,False)
            ck(b['id']+' ray '+axis,hit is not None,str(hit))
            outside=add(b['centreCm'],mul(b['axes'][('y','z','x')[idx]],b['halfExtentCm'][(idx+1)%3]+5))
            miss=U.SystemLibrary.line_trace_single(W,vec(add(outside,mul(d,-dist))),vec(add(outside,mul(d,dist))),U.TraceTypeQuery.TRACE_TYPE_QUERY1,False,ignored,U.DrawDebugTrace.NONE,False)
            ck(b['id']+' outside ray '+axis,miss is None,str(miss))
            sweep=U.SystemLibrary.sphere_trace_single(W,vec(start),vec(end),2,U.TraceTypeQuery.TRACE_TYPE_QUERY1,False,ignored,U.DrawDebugTrace.NONE,False)
            ck(b['id']+' 2cm swept sphere '+axis,sweep is not None,str(sweep))
        R['physics'].append(dict(id=b['id'],extentCm=arr(c.get_unscaled_box_extent()),query='3 axial ray hits, 3 exterior misses, 3 swept-sphere hits'))
    R['completed']=True
except BaseException as ex:R.update(error=str(ex),traceback=traceback.format_exc())
finally:
    R['passed']=R['completed'] and all(x['passed'] for x in R['checks']);(ROOT/(PH+'-result.json')).write_text(json.dumps(R,ensure_ascii=False,indent=2),encoding='utf-8')
print(TASK+' '+PH+' '+str(R['passed']))
if not R['completed']:raise RuntimeError(R.get('error'))
