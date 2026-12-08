"""Trace against the saved StaticMesh bodies in an empty, private Unreal world."""
import json
import os
from pathlib import Path
import unreal as u

lab=Path(os.environ['WF_CAVERN613_LAB'])
assert Path(u.Paths.project_dir()).resolve()==lab/'Automation/Work/Release382Assets'
assert '-nullrhi' in u.SystemLibrary.get_command_line().lower()
out=lab/'Automation/Evidence/RockStation613/author-p0'
spec=json.loads((out/'drift-source.json').read_bytes())
cuts=json.loads((out/'rock-joint/check-join.json').read_bytes())
world=u.EditorLoadingAndSavingUtils.new_blank_map(False)
actors=u.get_editor_subsystem(u.EditorActorSubsystem)
made=[]
def place(asset,location):
    mesh=u.load_asset(asset)
    assert mesh,asset
    vertices,indices,*_=u.ProceduralMeshLibrary.get_section_from_static_mesh(mesh,0,0)
    assert len(indices)>0 and len(vertices)>0
    actor=actors.spawn_actor_from_class(u.StaticMeshActor,u.Vector(0,0,0),transient=True)
    made.append(actor)
    part=actor.static_mesh_component
    part.set_mobility(u.ComponentMobility.MOVABLE)
    part.set_static_mesh(mesh)
    part.set_collision_profile_name('Custom',False)
    part.set_collision_enabled(u.CollisionEnabled.QUERY_ONLY)
    part.set_collision_object_type(u.CollisionChannel.ECC_WORLD_STATIC)
    part.set_collision_response_to_all_channels(u.CollisionResponseType.ECR_BLOCK)
    actor.set_actor_enable_collision(True)
    actor.set_actor_location_and_rotation(u.Vector(*location),u.Rotator(yaw=90),False,True)
    assert (actor.get_actor_location()-u.Vector(*location)).length()<.01
    return part
def point(y,offset,z):
    return u.Vector((-78-.7*(y-150)+offset)*100,y*100,z*100)
def query(a,b,radius=0):
    args=[u.TraceTypeQuery.TRACE_TYPE_QUERY1,True,[],u.DrawDebugTrace.NONE,False]
    hit=u.SystemLibrary.sphere_trace_single(world,a,b,radius,*args) if radius else u.SystemLibrary.line_trace_single(world,a,b,*args)
    return hit.to_tuple()[5] if hit else None
try:
    offsets=[-12,-9,-4,0,5,11]
    lines=[(point(139,x,z),point(192,x,z+1.325)) for x in offsets for z in (3.,7.,14.)]
    # RockB protrudes only into the low west edge; higher centre rays miss the old obstruction.
    lines.append((point(139,-13,2),point(192,-13,3.325)))
    controls={}
    for s in spec:
        c=place(s['Query'],s['location'])
        controls[s['id']]=sum(query(a,b,50) is not None for a,b in lines)
        c.set_collision_enabled(u.CollisionEnabled.NO_COLLISION)
    assert all(controls.values()),controls
    for s in spec:
        place(cuts['Query-'+s['Query'].split('/')[-1]]['asset'],s['location'])
    place('/Game/World428/RockStation613/SM_W14_MotherRock',[0,0,0])
    blocked=[i for i,(a,b) in enumerate(lines) if query(a,b,50) is not None]
    assert not blocked,blocked
    end=query(point(187,0,10),point(201,0,10))
    assert end and abs(end.y-19400)<1,end
    floors=[]
    for y in (140.,155.,175.,183.,188.,193.):
        hit=query(point(y,0,2),point(y,0,-6))
        assert hit and abs(hit.z-100*(-2.05+.025*(y-139)))<=5.2,(y,hit)
        floors.append([y,hit.z])
    roof=query(u.Vector(10000,-12200,3800),u.Vector(10000,-12200,14000))
    assert roof and abs(roof.z-8529)<2,roof
    record=dict(controls=controls,clearHalfMetreRadiusSweeps=len(lines),endWallCm=list(end.to_tuple()),
                galleryCentreFloorCm=floors,southLampRoofCm=roof.z,southLampSurfaceGapCm=roof.z-8494,
                method='saved UE StaticMeshActors, original complex query vs cut query plus actual mother rock')
    (out/'rock-joint/chaos.json').write_text(json.dumps(record,indent=2),'utf8')
finally:
    for actor in made:actors.destroy_actor(actor)
