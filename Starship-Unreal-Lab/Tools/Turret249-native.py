"""Fixed isolated MAIN249 Chaos collision cook, hierarchy and query acceptance."""
from pathlib import Path
import json,os,traceback,math
import unreal as U
ROOT=Path(U.Paths.project_dir()).resolve();assert os.environ.get('WAYFARER_TURRET249_FIXED')=='MAIN249'
assert json.loads((ROOT/'turret249-marker.json').read_text())['task']=='MAIN249'
P=json.loads((ROOT/'Input/plan.json').read_text('utf-8'));EA=U.EditorAssetLibrary;GS=U.GeometryScript_Collision
PH='reload' if (ROOT/'create-result.json').exists() else 'create';NEW=PH=='create'
R=dict(task='MAIN249',phase=PH,checks=[],geometry=[],queries=[],completed=False,gpu=False,installed=False)
def ck(n,b,d=None):R['checks'].append(dict(name=n,passed=bool(b),detail=d))
def v(a):return U.Vector(*a)
def a(v):return [v.x,v.y,v.z]
def plus(a,b):return [x+y for x,y in zip(a,b)]
def times(a,k):return [x*k for x in a]
def mat(r,q):return [sum(r[i][j]*q[j] for j in range(3)) for i in range(3)]
def save(o):assert EA.save_loaded_asset(o,False)
def vec_text(q):return '(X=%.12g,Y=%.12g,Z=%.12g)'%tuple(q)
try:
    meshes={}
    for spec in P['meshes']:
        mid=spec['id'];owner='base' if mid.startswith('base_') else mid;site=mid[-2:] if owner=='base' else 'T2'
        shapes=[s for s in P['shapes'] if s['owner']==owner and s.get('site',site)==site]
        path='/Game/Turret249/Meshes/'+spec['name']
        if NEW:
            mesh=EA.duplicate_asset('/Game/Turret248/Meshes/'+spec['name'],path);assert mesh
            elems=[]
            for shape in shapes:
                points=shape['extremeVerticesCm']
                lo=[min(p[i] for p in points) for i in range(3)];hi=[max(p[i] for p in points) for i in range(3)]
                elems.append('(VertexData=('+','.join(vec_text(p) for p in points)+'),ElemBox=(Min='+vec_text(lo)+',Max='+vec_text(hi)+',IsValid=1))')
            sc=U.GeometryScriptSimpleCollision();sc.import_text('(AggGeom=(ConvexElems=('+','.join(elems)+')))')
            GS.set_simple_collision_of_static_mesh(sc,mesh,U.GeometryScriptSetSimpleCollisionOptions(),U.GeometryScriptSetStaticMeshCollisionOptions())
            save(mesh)
        mesh=U.load_asset(path);meshes[mid]=mesh
        sc=GS.get_simple_collision_from_static_mesh(mesh);count=GS.get_simple_collision_shape_count(sc)
        (ROOT/(PH+'-'+mid+'-collision.txt')).write_text(sc.export_text(),'utf-8')
        ck(mid+' cooked shape count',count==len(shapes),count)
        ck(mid+' geometry unchanged',mesh.get_num_triangles(0)==spec['triangles'])
        R['geometry'].append(dict(id=mid,shapes=count))
    world=U.EditorLoadingAndSavingUtils.new_blank_map(False) if NEW else U.EditorLoadingAndSavingUtils.load_map('/Game/Turret249/Assembly')
    assert world;actors={}
    if NEW:
        for site in ('T1','T2'):
            for part in P['assembly']['parts']:
                pid=part['partId'];key=site+'_'+pid;mid=pid+'_'+site if pid=='base' else pid
                actor=U.EditorLevelLibrary.spawn_actor_from_class(U.StaticMeshActor,v([0,0,0]));actor.set_actor_label('T249_'+key);c=actor.static_mesh_component
                c.set_static_mesh(meshes[mid]);c.set_mobility(U.ComponentMobility.MOVABLE)
                # StaticMeshComponent otherwise restores the asset default on registration/reload.
                c.set_collision_profile_name('Custom',False);c.set_collision_enabled(U.CollisionEnabled.QUERY_ONLY)
                c.set_collision_object_type(U.CollisionChannel.ECC_WORLD_DYNAMIC);c.set_collision_response_to_all_channels(U.CollisionResponseType.ECR_IGNORE);c.set_collision_response_to_channel(U.CollisionChannel.ECC_VISIBILITY,U.CollisionResponseType.ECR_BLOCK);c.set_editor_property('generate_overlap_events',False)
                actors[key]=actor
                if part['parent']:actor.attach_to_actor(actors[site+'_'+part['parent']],'',U.AttachmentRule.KEEP_RELATIVE,U.AttachmentRule.KEEP_RELATIVE,U.AttachmentRule.KEEP_RELATIVE,False)
                actor.set_actor_relative_location(v(part['translationCm']),False,True)
                if pid=='base':actor.set_actor_location(v(P['sites'][site]['originUeCm']),False,True)
        ck('save candidate map',U.EditorLoadingAndSavingUtils.save_map(world,'/Game/Turret249/Assembly'))
    else:
        actors={x.get_actor_label()[5:]:x for x in U.EditorLevelLibrary.get_all_level_actors() if x.get_actor_label().startswith('T249_')}
    assert len(actors)==10
    for pose in P['poses']:
        for site in ('T1','T2'):
            for pid in ('yaw','arm','carrier'):
                rot=U.Rotator(pitch=0,yaw=pose['yaw'],roll=0) if pid=='yaw' else U.Rotator(pitch=pose['arm'] if pid=='arm' else pose['pitch'],yaw=0,roll=0)
                actors[site+'_'+pid].set_actor_relative_rotation(rot,False,True)
            for pid in ('base','yaw','arm','carrier','barrels'):
                actor=actors[site+'_'+pid];c=actor.static_mesh_component;mid=pid+'_'+site if pid=='base' else pid
                tf=pose['parts'][pid];origin=plus(P['sites'][site]['originUeCm'],tf['translationCm'])
                point=lambda q:v(plus(mat(tf['rotationMatrix'],q),origin))
                worst=0;bad=0
                for q in P['ownerPoints'][mid]:
                    dist,closest=c.get_closest_point_on_collision(point(q))
                    if dist<0 or dist>.10:bad+=1
                    worst=max(worst,float(dist))
                ck(site+'/'+pose['name']+'/'+pid+' surface collision coverage',bad==0,dict(points=len(P['ownerPoints'][mid]),uncovered=bad,maxDistanceCm=worst))
                # QueryOnly Visibility blocks; Pawn/Camera ignored. No engine physics simulation.
                profile=dict(enabled=str(c.get_collision_enabled()),pawn=str(c.get_collision_response_to_channel(U.CollisionChannel.ECC_PAWN)),camera=str(c.get_collision_response_to_channel(U.CollisionChannel.ECC_CAMERA)),useDefault=c.get_editor_property('use_default_collision'))
                ck(site+'/'+pose['name']+'/'+pid+' collision profile',c.get_collision_enabled()==U.CollisionEnabled.QUERY_ONLY and c.get_collision_response_to_channel(U.CollisionChannel.ECC_PAWN)==U.CollisionResponseType.ECR_IGNORE and c.get_collision_response_to_channel(U.CollisionChannel.ECC_CAMERA)==U.CollisionResponseType.ECR_IGNORE and not profile['useDefault'],profile)
                if pose['name'] in ('ready','stowed','yaw-positive'):
                    ignored=[x for x in actors.values() if x!=actor]
                    for shape in [s for s in P['shapes'] if s['owner']==pid and s.get('site',site)==site]:
                        pts=shape['extremeVerticesCm'];center=[sum(q[i] for q in pts)/len(pts) for i in range(3)]
                        lo=[min(q[i] for q in pts) for i in range(3)];hi=[max(q[i] for q in pts) for i in range(3)]
                        start=[lo[0]-10,center[1],center[2]];end=[hi[0]+10,center[1],center[2]]
                        hit=U.SystemLibrary.line_trace_single(world,point(start),point(end),U.TraceTypeQuery.TRACE_TYPE_QUERY1,False,ignored,U.DrawDebugTrace.NONE,False)
                        sphere=U.SystemLibrary.sphere_trace_single(world,point(start),point(end),.2,U.TraceTypeQuery.TRACE_TYPE_QUERY1,False,ignored,U.DrawDebugTrace.NONE,False)
                        ck(site+'/'+pose['name']+'/'+shape['id']+' actual line and sphere queries',hit is not None and sphere is not None)
                    allpts=P['ownerPoints'][mid];hi=[max(q[i] for q in allpts) for i in range(3)];lo=[min(q[i] for q in allpts) for i in range(3)]
                    outside1=[hi[0]+5,lo[1]-10,hi[2]+5];outside2=[hi[0]+5,hi[1]+10,hi[2]+5]
                    miss=U.SystemLibrary.line_trace_single(world,point(outside1),point(outside2),U.TraceTypeQuery.TRACE_TYPE_QUERY1,False,ignored,U.DrawDebugTrace.NONE,False)
                    ck(site+'/'+pose['name']+'/'+pid+' exterior ray misses',miss is None)
            R['queries'].append(dict(site=site,pose=pose['name']))
    R['completed']=True
except BaseException as ex:R.update(error=str(ex),traceback=traceback.format_exc())
finally:
    R['passed']=R['completed'] and all(x['passed'] for x in R['checks']);(ROOT/(PH+'-result.json')).write_text(json.dumps(R,ensure_ascii=False,indent=2),'utf-8')
print('MAIN249 '+PH+' '+str(R['passed']))
if not R['completed']:raise RuntimeError(R.get('error'))
