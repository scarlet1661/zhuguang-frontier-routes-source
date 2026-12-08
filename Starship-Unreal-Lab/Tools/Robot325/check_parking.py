"""Conservative occupancy check on native Pawn-blocking triangles along the final approach."""
from pathlib import Path
import json
import unreal as ue

root = Path(ue.Paths.project_dir()).resolve()
out = root / 'Automation/Evidence/RobotBench325'
fit = json.loads((out/'station-fit.json').read_text('utf8'))
assert ue.get_editor_subsystem(ue.LevelEditorSubsystem).load_level('/Game/Wayfarer/Maps/WayfarerPlay')
base = fit['benchRoot']
old = fit['stage324StopsXY'][0]
low = [min(old[i],base[i])-32 for i in range(2)] + [base[2]]
high = [max(old[i],base[i])+32 for i in range(2)] + [base[2]+178]

def xyz(v):
    return (v.x,v.y,v.z)


def dot(a,b):
    return sum(x*y for x,y in zip(a,b))


def cross(a,b):
    return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])


def touches_box(tri,lo,hi):
    center = [(a+b)/2 for a,b in zip(lo,hi)]
    half = [(b-a)/2 for a,b in zip(lo,hi)]
    points = [tuple(a-b for a,b in zip(p,center)) for p in tri]
    edges = [tuple(a-b for a,b in zip(points[i],points[i-1])) for i in range(3)]
    box_axes = [(1,0,0),(0,1,0),(0,0,1)]
    axes = box_axes + [cross(edges[0],edges[1])] + [cross(e,axis) for axis in box_axes for e in edges]
    for axis in axes:
        radius = dot(half,tuple(abs(k) for k in axis))
        span = [dot(p,axis) for p in points]
        if min(span)>radius+1e-6 or max(span)<-radius-1e-6:
            return False
    return True


control_low = [*low[:2],low[2]-35]
tested, hits, floor = [],set(),set()
for actor in ue.get_editor_subsystem(ue.EditorActorSubsystem).get_all_level_actors():
    if not actor.get_actor_enable_collision():
        continue
    for comp in actor.get_components_by_class(ue.StaticMeshComponent):
        mesh = comp.static_mesh
        if not mesh or comp.get_collision_enabled()==ue.CollisionEnabled.NO_COLLISION:
            continue
        if comp.get_collision_response_to_channel(ue.CollisionChannel.ECC_PAWN)!=ue.CollisionResponseType.ECR_BLOCK:
            continue
        center,ext,_ = ue.SystemLibrary.get_component_bounds(comp)
        if any(a>h or b<l for a,b,l,h in zip(xyz(center-ext),xyz(center+ext),control_low,high)):
            continue
        flag = mesh.get_editor_property('body_setup').get_editor_property('collision_trace_flag')
        assert flag==ue.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE, mesh.get_path_name()
        xf = comp.get_world_transform()
        label = actor.get_actor_label()
        tested.append(label)
        for sec in range(mesh.get_num_sections(0)):
            vs, ids, _, _, _ = ue.ProceduralMeshLibrary.get_section_from_static_mesh(mesh,0,sec)
            vs = [xyz(xf.transform_location(v)) for v in vs]
            for i in range(0,len(ids),3):
                tri = [vs[j] for j in ids[i:i+3]]
                if touches_box(tri,low,high):
                    hits.add(label)
                if touches_box(tri,control_low,high):
                    floor.add(label)
assert any('contact_0131' in s for s in floor),('positive control missed ship floor',tested,floor)
report = dict(task='MAIN325', map='WayfarerPlay', radiusCm=32, halfHeightCm=89,
              method='AABB enclosing capsule along direct segment; triangle SAT on map query-blocking meshes',
              bounds=[low,high], tested=tested, blocking=sorted(hits), lowered35Control=sorted(floor),
              staticRoutePassed=not hits, dynamicPawnTest=False)
(out/'station-capsule.json').write_text(json.dumps(report,indent=2),encoding='utf8')
assert report['staticRoutePassed'], report
