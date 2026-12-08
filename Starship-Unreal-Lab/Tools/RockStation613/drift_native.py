"""Transient Chaos scene for the north-drift proposal in the isolated editor."""
import hashlib
import json
import os
from pathlib import Path
import unreal as u

lab=Path(os.environ['WF_DRIFT613_LAB'])
e=lab/'Automation/Evidence/RockStation613'
out=Path(os.environ['WF_DRIFT613_RUN'])
assert out.parent==e and Path(u.Paths.project_dir()).resolve()==lab/'Automation/Work/Release382Assets'
assert '-nullrhi' in u.SystemLibrary.get_command_line().lower()
src=e/'north-query-study-cm.json'
payload=json.loads(src.read_bytes())
world=u.EditorLoadingAndSavingUtils.new_blank_map(False)
actors=u.get_editor_subsystem(u.EditorActorSubsystem)
created=[]

def place(key):
    actor=actors.spawn_actor_from_class(u.DynamicMeshActor,u.Vector(0,0,0),transient=True)
    created.append(actor)
    component=actor.get_dynamic_mesh_component()
    buffers=u.GeometryScriptSimpleMeshBuffers()
    buffers.vertices=[u.Vector(*v) for v in payload[key]['vertices']]
    buffers.triangles=[u.IntVector(*v) for v in payload[key]['triangles']]
    dynamic=component.get_dynamic_mesh()
    u.GeometryScript_MeshEdits.append_buffers_to_mesh(dynamic,buffers)
    assert dynamic.get_triangle_count()==len(payload[key]['triangles']),key
    component.set_collision_profile_name('BlockAll')
    component.set_complex_as_simple_collision_enabled(True,True)
    component.set_collision_enabled(u.CollisionEnabled.QUERY_ONLY)
    component.update_collision(False)
    return actor,component

def point(y,z,xoff=0):
    return u.Vector((-78-.7*(y-150)+xoff)*100,y*100,z*100)

def query(start,end,radius=0):
    args=[u.TraceTypeQuery.TRACE_TYPE_QUERY1,True,[],u.DrawDebugTrace.NONE,False]
    if radius:hit=u.SystemLibrary.sphere_trace_single(world,start,end,radius,*args)
    else:hit=u.SystemLibrary.line_trace_single(world,start,end,*args)
    if hit is None:return None
    values=hit.to_tuple()
    v=values[5]
    return [v.x,v.y,v.z]

def require(condition,detail):
    if not condition:raise RuntimeError(str(detail))

report={'passed':False,'nativeTool':'Unreal Editor / Chaos, transient mesh actors, NullRHI',
        'ordinaryClient':False,'personalSaveAccessed':False,'inputSHA256':hashlib.sha256(src.read_bytes()).hexdigest()}
try:
    old,oldcomp=place('old')
    a,b=point(138,4),point(191,5.325)
    baseline=query(a,b,100)
    report['originalSphereImpactCm']=baseline
    require(baseline is not None,'Control: original rock did not block the load path')
    oldcomp.set_collision_enabled(u.CollisionEnabled.NO_COLLISION)
    place('replacement')
    place('deck')
    report['centreOneMetreSphereClear']=query(a,b,100) is None
    require(report['centreOneMetreSphereClear'],'Replacement still blocks load path')
    wall=query(point(188,12),point(200,12))
    report['endWallImpactCm']=wall
    require(wall is not None and abs(wall[1]-19400)<1,'Replacement has no end wall at Y 194 m')
    floors=[]
    for y in (138.95,139.05,155.,180.,193.):
        floor=query(point(y,2),point(y,-4))
        target=(-2.05+.025*max(y-139,0))*100
        require(floor is not None and abs(floor[2]-target)<1,('Unexpected floor at',y,floor,target))
        floors.append({'yM':y,'nativeZCm':floor[2],'expectedZCm':target})
    report['floors']=floors
    report['passed']=True
finally:
    for actor in created:actors.destroy_actor(actor)
    (out/'result.json').write_text(json.dumps(report,indent=2),'utf8')
