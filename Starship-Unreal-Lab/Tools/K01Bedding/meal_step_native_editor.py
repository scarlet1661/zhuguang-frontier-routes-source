"""Unreal commandlet for table contact, hollow cabinet contact, and the five display pieces."""
import json
import os
from pathlib import Path
import runpy

import unreal as u


lab = Path(os.environ["WF_DECK_LAB"])
out = Path(os.environ["WF_VISUAL_STUDY_DIR"])
assert out.parent == lab / "Automation/Evidence/K01BeddingStudy/galley-dining-b"
assert out.name in ("stepped-cabinet", "flush-cabinet")
assert Path(u.Paths.project_dir()).resolve() == lab / "Automation/Work/Release382Assets"
assert "-nullrhi" in u.SystemLibrary.get_command_line().lower()
phase = os.environ["WF_DECK_PHASE"]
runpy.run_path(str(lab / "Tools/CargoDeck753/native.py"))
plan = json.loads((out / "model/fixed-contact.json").read_bytes())
source = {row["id"]: row for row in json.loads((lab / "SourceData/import-manifest.json").read_bytes())["colliders"]}
base = {row["id"]: row for row in json.loads((out.parent / "contacts.json").read_bytes())}


def box(lo, hi):
    return {(i, j, k): ((lo, hi)[i][0], (lo, hi)[j][1], (lo, hi)[k][2])
            for i in (0, 1) for j in (0, 1) for k in (0, 1)}


def table_span(left, right):
    vertices = {}
    for i, (x, front, back, z) in enumerate((left, right)):
        for j, y in enumerate((front, back)):
            for k, height in enumerate((z-plan["tableThickness"], z)):
                vertices[i, j, k] = (x, y, height)
    return vertices


def translate(point, offset):
    return [a+b for a,b in zip(point,offset)]


def vector(v):
    return (v.x, v.y, v.z)


table = source["contact_0201"]
stock_top = box(table["boundsMin"], table["boundsMax"])
seat = box(*base["contact_0201"]["shipBounds"])
stowed = source["contact_0202"]
offset = base["contact_0202"]["offset"]
stock_case = box(translate(stowed["boundsMin"], offset), translate(stowed["boundsMax"], offset))
stations = plan["tableStations"]
if out.name == "flush-cabinet":
    assert stations[0][0] <= 165.1 and stations[-1][0] >= 390.
    assert all(abs(row[3]-86.75)<.01 for row in stations), "entire worktop must be flush"
    # Retain outline corner radii, merge coplanar runs across the full-width top.
    stations = [row for i,row in enumerate(stations)
                if i in (0,len(stations)-1) or stations[i-1][1:] != row[1:] or row[1:] != stations[i+1][1:]]
spans = [table_span(a,b) for a,b in zip(stations,stations[1:])]
solids = [box(row["min"],row["max"]) for row in plan["cabinetBoxes"]]
assert len(spans) >= 3 and len(solids) >= 6
layouts = {
    "contact_0201": ([stock_top,seat], [spans[0],seat,*spans[1:]]),
    "contact_0202": ([stock_case], solids),
}
report = {}
for part, (stock, target) in layouts.items():
    asset = base[part]["asset"]
    pivot = source[part]["origin"]
    mesh = u.load_asset(asset)
    desc = mesh.get_static_mesh_description(0)
    if phase == "import":
        assert desc.get_vertex_count() == 8*len(stock)
        for index in range(desc.get_vertex_count()):
            vid = u.VertexID(index)
            pos = translate(vector(desc.get_vertex_position(vid)),pivot)
            matches = [(n,corner) for n,src in enumerate(stock) for corner,vert in src.items()
                       if max(abs(a-b) for a,b in zip(pos,vert)) < .005]
            assert len(matches) == 1,(part,index,pos,matches)
            n,corner = matches[0]
            dest = target[n][corner]
            desc.set_vertex_position(vid,u.Vector(*(a-b for a,b in zip(dest,pivot))))
        for prism in target[len(stock):]:
            start = desc.get_vertex_count()
            desc.create_cube(u.Vector(),u.Vector(1,1,1),u.PolygonGroupID(0))
            for index in range(start,desc.get_vertex_count()):
                vid = u.VertexID(index)
                key = tuple(int(t>0) for t in vector(desc.get_vertex_position(vid)))
                desc.set_vertex_position(vid,u.Vector(*(a-b for a,b in zip(prism[key],pivot))))
        mesh.build_from_static_mesh_descriptions([desc],False,False)
        assert u.EditorAssetLibrary.save_loaded_asset(mesh,False),asset
    assert mesh.get_num_triangles(0) == 12*len(target),asset
    desc = mesh.get_static_mesh_description(0)
    vertices = [translate(vector(desc.get_vertex_position(u.VertexID(i))),pivot) for i in range(desc.get_vertex_count())]
    for shape in target:
        for pos in shape.values():
            assert any(max(abs(a-b) for a,b in zip(pos,other))<.002 for other in vertices),(part,pos)
    body = mesh.get_editor_property("body_setup")
    assert body.get_editor_property("double_sided_geometry")
    assert body.get_editor_property("collision_trace_flag") == u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE
    world = u.EditorLoadingAndSavingUtils.new_blank_map(False)
    actors = u.get_editor_subsystem(u.EditorActorSubsystem)
    actor = actors.spawn_actor_from_class(u.StaticMeshActor,u.Vector(*pivot),transient=True)
    traces = {}
    try:
        actor.static_mesh_component.set_static_mesh(mesh)
        actor.static_mesh_component.set_collision_profile_name("BlockAll")

        def probe(name,start,end,axis,expected):
            hit = u.SystemLibrary.line_trace_single(world,u.Vector(*start),u.Vector(*end),
                        u.TraceTypeQuery.TRACE_TYPE_QUERY1,False,[],u.DrawDebugTrace.NONE,False)
            value = round(vector(hit.to_tuple()[5])[axis],3) if hit else None
            if expected is None:
                assert value is None,(name,value)
            else:
                assert value is not None and abs(value-expected)<.03,(name,expected,value)
            traces[name] = {"from":start,"to":end,"expected":expected,"hit":value}

        if part == "contact_0201":
            for n,(a,b) in enumerate(zip(stations,stations[1:])):
                x = (a[0]+b[0])/2
                probe("table top "+str(n),(x,250,115),(x,250,61),2,(a[3]+b[3])/2)
            if out.name == "flush-cabinet":
                for x in (285.,305.,323.,355.):
                    probe("flush transition "+str(x),(x,225,100),(x,225,70),2,86.75)
            probe("seat cushion",(230,170,66),(230,170,34),2,seat[1,1,1][2])
        else:
            boxes = plan["cabinetBoxes"]
            by_name = {row["name"]: row for row in boxes}
            surfaces = [by_name[key] for key in ("cupboardFloor","shelf1","shelf2","upperJamb")]
            for lower,upper in zip(surfaces,surfaces[1:]):
                z = round((lower["max"][2]+upper["min"][2])/2,3)
                x = 355.
                y = min(row["min"][1] for row in boxes if row["min"][0] <= x <= row["max"][0]
                        and row["min"][2] <= z <= row["max"][2])
                assert y>280,("open shelf is obstructed",z,y)
                probe("reach through opening at "+str(z),(x,180,z),(x,295,z),1,y)
            for row in surfaces[1:3]:
                z = row["max"][2]
                probe("shelf top "+str(z),(355,235,z+3),(355,235,z-2),2,z)
                probe("door clears shelf "+str(z),(355,202,z+3),(355,202,z-2),2,None)
    finally:
        actors.destroy_actor(actor)
    report[part] = {"path":asset, "triangles":mesh.get_num_triangles(0),"probes":traces}
(out / ("contacts-"+phase+".json")).write_text(json.dumps(report,indent=2),encoding="utf8")
(out / os.environ["WF_MEAL_DONE"]).write_bytes(b"ok")
