"""UE commandlet for the isolated visible parts and the three edited cabin contact meshes."""
import json
import os
from itertools import product
from pathlib import Path
import unreal as u

lab = Path(os.environ["WF_DECK_LAB"])
out = Path(os.environ["WF_VISUAL_STUDY_DIR"]).resolve()
phase = os.environ["WF_DECK_PHASE"]
assert out == lab / "Automation/Evidence/K01BeddingStudy/galley-dining-b"
assert Path(u.Paths.project_dir()).resolve() == lab / "Automation/Work/Release382Assets"
assert "-nullrhi" in u.SystemLibrary.get_command_line().lower()

manifest = json.loads((lab / "SourceData/import-manifest.json").read_bytes())
boxes = {entry["id"]: entry for entry in manifest["colliders"]}
contacts = json.loads((out / "contacts.json").read_bytes())
actors = u.get_editor_subsystem(u.EditorActorSubsystem)
world = u.EditorLoadingAndSavingUtils.new_blank_map(False)
report = {}


def points(description):
    result = []
    for i in range(description.get_vertex_count()):
        v = description.get_vertex_position(u.VertexID(i))
        result.append(tuple(round(x, 3) for x in (v.x, v.y, v.z)))
    return result


def box_corners(bounds):
    return set(tuple(round(a, 3) for a in pair) for pair in product(*zip(*bounds)))


def top_probe(bounds):
    return [round((bounds[0][k] + bounds[1][k]) / 2, 3) for k in (0, 1)]


def check_top(xy, height):
    start = u.Vector(*xy, height + 8)
    end = u.Vector(*xy, height - 8)
    h = u.SystemLibrary.line_trace_single(world, start, end, u.TraceTypeQuery.TRACE_TYPE_QUERY1,
                                           False, [], u.DrawDebugTrace.NONE, False)
    return None if not h else round(h.to_tuple()[5].z, 3)


for item in contacts:
    key = item["id"]
    original = boxes[key]
    origin = original["origin"]
    stock_bounds = [original["boundsMin"], original["boundsMax"]]
    stock_local = [[round(v - pivot, 3) for v, pivot in zip(end, origin)] for end in stock_bounds]
    mesh = u.load_asset(item["asset"])
    assert isinstance(mesh, u.StaticMesh) and mesh.get_num_lods() == 1, key
    description = mesh.get_static_mesh_description(0)
    if phase == "import":
        assert mesh.get_num_triangles(0) == 12 and set(points(description)) == box_corners(stock_local), key
    if item["operation"] == "move":
        delta = item["offset"]
        ship_bounds = [[v + shift for v, shift in zip(end, delta)] for end in stock_bounds]
        target_local = [[v + shift for v, shift in zip(end, delta)] for end in stock_local]
        expected_points = box_corners(target_local)
        if phase == "import":
            for i in range(description.get_vertex_count()):
                vid = u.VertexID(i)
                p = description.get_vertex_position(vid)
                description.set_vertex_position(vid, p + u.Vector(*delta))
        faces = 12
    else:
        assert item["operation"] == "appendBox", item
        ship_bounds = item["shipBounds"]
        local = [[v - pivot for v, pivot in zip(end, origin)] for end in ship_bounds]
        expected_points = box_corners(stock_local) | box_corners(local)
        if phase == "import":
            first = description.get_vertex_count()
            half = u.Vector(*[(b - a) / 2 for a, b in zip(*local)])
            centre = u.Vector(*[(a + b) / 2 for a, b in zip(*local)])
            # UE's CreateCube constructs a symmetric cube; apply its centre separately.
            description.create_cube(u.Vector(), half, u.PolygonGroupID(0))
            for i in range(first, description.get_vertex_count()):
                vid = u.VertexID(i)
                description.set_vertex_position(vid, description.get_vertex_position(vid) + centre)
        faces = 24

    if phase == "import":
        mesh.build_from_static_mesh_descriptions([description], False, False)
        assert u.EditorAssetLibrary.save_loaded_asset(mesh, False), key
    assert mesh.get_num_triangles(0) == faces and set(points(mesh.get_static_mesh_description(0))) == expected_points, key
    body = mesh.get_editor_property("body_setup")
    assert body.get_editor_property("collision_trace_flag") == u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE, key
    assert body.get_editor_property("double_sided_geometry"), key
    actor = actors.spawn_actor_from_class(u.StaticMeshActor, u.Vector(*origin), transient=True)
    try:
        component = actor.static_mesh_component
        component.set_static_mesh(mesh)
        component.set_collision_profile_name("BlockAll")
        height = ship_bounds[1][2]
        hit = check_top(top_probe(ship_bounds), height)
        assert hit is not None and abs(hit - height) < .03, (key, hit, height)
        row = {"operation": item["operation"], "triangles": faces, "newBoundsShipCm": ship_bounds,
               "chaosTopHitZCm": hit, "nativeDoubleSidedComplexAsSimple": True}
        old_hit = check_top(top_probe(stock_bounds), stock_bounds[1][2])
        if item.get("oldCentreMustClear"):
            assert old_hit is None, (key, old_hit)
        else:
            assert old_hit is not None and abs(old_hit - stock_bounds[1][2]) < .03, (key, old_hit)
        row["originalTopRayZCm"] = old_hit
        report[key] = row
    finally:
        actors.destroy_actor(actor)

(out / ("contacts-" + phase + ".json")).write_text(json.dumps(report, indent=2), encoding="utf8")
(out / os.environ["WF_GALLEY_STAGE_DONE"]).write_text("ok", encoding="ascii")
