"""Rebuild the fixed B galley collider around the two actual appliance cavities."""
import json
import os
from itertools import product
from pathlib import Path

import unreal as u


LAB = Path(os.environ["WF_DECK_LAB"])
OUT = LAB / "Automation/Evidence/K01BeddingStudy/galley-dining-b/open-doors"
assert str(OUT.resolve()) == os.environ["WF_VISUAL_STUDY_DIR"]
assert Path(u.Paths.project_dir()).resolve() == LAB / "Automation/Work/Release382Assets"
assert "-nullrhi" in u.SystemLibrary.get_command_line().lower()
PHASE = os.environ["WF_DECK_PHASE"]
ID = "contact_0198"
ASSET = "/Game/Wayfarer/Meshes/batch_017_contact_0198"
stock = next(r for r in json.loads((LAB/"SourceData/import-manifest.json").read_bytes())["colliders"] if r["id"] == ID)
origin = stock["origin"]
old = [stock["boundsMin"], stock["boundsMax"]]
tower = next(r["shipBounds"] for r in json.loads((OUT.parent/"contacts.json").read_bytes()) if r["id"] == ID)


def cavity(outer, opening, back_y):
    """Partition a closed prism, preserving the entire shell outside the forward-facing opening."""
    (x0, y0, z0), (x1, y1, z1) = outer
    l, r, b, t = opening
    assert x0 < l < r < x1 and y0 < back_y < y1 and z0 < b < t < z1
    return [
        [(x0,y0,z0), (x1,y1,b)],
        [(x0,y0,t), (x1,y1,z1)],
        [(x0,y0,b), (l,y1,t)],
        [(r,y0,b), (x1,y1,t)],
        [(l,y0,b), (r,back_y,t)],
    ]


oven = cavity(old, (-131.20,-72.20,26.9,66.80), -241.27)
cold = cavity(tower, (-187.75,-154.75,47.55,149.85), -263.90)
shelves = [[(-187.45,-261.9,z-.65),(-155.05,-216.84,z)] for z in (84.2,116.2)]


def local(box):
    return [[coord-pivot for coord,pivot in zip(point,origin)] for point in box]


def corners(box):
    return {tuple(round(value,3) for value in p) for p in product(*zip(*box))}


def xyz(v):
    return tuple(round(t,3) for t in (v.x,v.y,v.z))


mesh = u.load_asset(ASSET)
desc = mesh.get_static_mesh_description(0)
if PHASE == "import":
    # The incoming private asset already contains the lower cabinet and tower.
    assert mesh.get_num_triangles(0) == 24 and desc.get_vertex_count() == 16
    existing_sets = [corners(local(bounds)) for bounds in (old,tower)]
    assert {xyz(desc.get_vertex_position(u.VertexID(i))) for i in range(16)} == set.union(*existing_sets)
    for i in range(16):
        vid = u.VertexID(i)
        pos = desc.get_vertex_position(vid)
        is_original = xyz(pos) in existing_sets[0]
        bounds, floor = (old,oven[0]) if is_original else (tower,cold[0])
        if abs(pos.z + origin[2] - bounds[1][2]) < .01:
            pos.z = floor[1][2] - origin[2]
            desc.set_vertex_position(vid,pos)
    for bounds in oven[1:] + cold[1:] + shelves:
        box = local(bounds)
        centre = u.Vector(*[(a+b)/2 for a,b in zip(*box)])
        half = u.Vector(*[(b-a)/2 for a,b in zip(*box)])
        start = desc.get_vertex_count()
        desc.create_cube(u.Vector(),half,u.PolygonGroupID(0))
        for i in range(start,desc.get_vertex_count()):
            vid = u.VertexID(i)
            desc.set_vertex_position(vid,desc.get_vertex_position(vid)+centre)
    mesh.build_from_static_mesh_descriptions([desc],False,False)
    assert u.EditorAssetLibrary.save_loaded_asset(mesh,False)

boxes = oven+cold+shelves
assert mesh.get_num_triangles(0) == 12*len(boxes)
desc = mesh.get_static_mesh_description(0)
assert {xyz(desc.get_vertex_position(u.VertexID(i))) for i in range(desc.get_vertex_count())} == set.union(*(corners(local(b)) for b in boxes))
body = mesh.get_editor_property("body_setup")
assert body.get_editor_property("collision_trace_flag") == u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE
assert body.get_editor_property("double_sided_geometry")

world = u.EditorLoadingAndSavingUtils.new_blank_map(False)
actors = u.get_editor_subsystem(u.EditorActorSubsystem)
actor = actors.spawn_actor_from_class(u.StaticMeshActor,u.Vector(*origin),transient=True)
probes = {}
try:
    component = actor.static_mesh_component
    component.set_static_mesh(mesh)
    component.set_collision_profile_name("BlockAll")

    def probe(name,start,end,index,wanted):
        h = u.SystemLibrary.line_trace_single(world,u.Vector(*start),u.Vector(*end),
                                              u.TraceTypeQuery.TRACE_TYPE_QUERY1,False,[],u.DrawDebugTrace.NONE,False)
        actual = xyz(h.to_tuple()[5])[index] if h else None
        assert actual is None if wanted is None else actual is not None and abs(actual-wanted)<.03,(name,actual,wanted)
        probes[name] = dict(startShipCm=start,endShipCm=end,expectedCm=wanted,hitCm=actual)

    for z in (72.,100.,135.):
        probe("fridge back at z" + str(z), (-170,-165,z),(-170,-280,z),1,-263.90)
    for z in (84.2,116.2):
        probe("fridge shelf top "+str(z),(-172,-235,z+7),(-172,-235,z-5),2,z)
        probe("clear door rack pocket "+str(z),(-172,-207,z+7),(-172,-207,z-5),2,None)
    probe("oven inside rails",(-101,-150,48),(-101,-260,48),1,-241.27)
    probe("right cabinet remains",(-35,-150,48),(-35,-230,48),1,old[1][1])
    probe("tower side remains",(-151,-232,97),(-163,-232,97),0,tower[1][0])
    probe("passage before open fridge",(-181,-155,100),(-181,-197.5,100),1,None)
    probe("passage before oven",(-101,-143,48),(-101,-196,48),1,None)
finally:
    actors.destroy_actor(actor)

record = dict(asset=ASSET, triangles=mesh.get_num_triangles(0), boxes=len(boxes), probes=probes)
(OUT / ("contacts-"+PHASE+".json")).write_text(json.dumps(record,indent=2),encoding="utf8")
(OUT / os.environ["WF_GALLEY_STAGE_DONE"]).write_bytes(b"ok")
