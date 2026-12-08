"""NullRHI native assembly and independent reopen, restricted to a new QA level."""
import hashlib
import json
import os
from pathlib import Path
import re
import struct
import traceback

import unreal as ue

work = Path(__file__).resolve().parent
plan = json.loads((work / "plan.json").read_text(encoding="utf-8"))
host = Path(ue.Paths.project_dir()).resolve()
assert os.environ.get("WAYFARER_MINE_ASSEMBLY") == "MAIN282"
assert host == Path(os.environ["TEMP"]) / "WayfarerRuntimeBuild/20261029-200714-340daa6c"
assert work == host / "Input282" / plan["group"] and re.fullmatch(r"R[0-9]{6}", plan["group"])
phase = os.environ["WAYFARER_MINE_PHASE"]
assert phase in ("assemble", "reopen")
create = phase == "assemble"
destination = "/Game/World282/" + plan["group"]
assets = ue.EditorAssetLibrary
editor = ue.get_default_object(ue.StaticMeshEditorSubsystem)
result = dict(phase=phase, passed=False, pieces=[], gpu=False)


def slot_names(mesh):
    return [str(m.get_editor_property("imported_material_slot_name")) for m in mesh.static_materials]


def geometry(mesh, lod, section):
    vertices, indices, _, _, _ = ue.ProceduralMeshLibrary.get_section_from_static_mesh(mesh, lod, section)
    positions = [struct.pack("<3f", point.x, point.y, point.z) for point in vertices]
    triangles = []
    for i in range(0, len(indices), 3):
        a, b, c = (positions[indices[i + j]] for j in range(3))
        triangles.append(min(a + b + c, b + c + a, c + a + b))
    return len(triangles), hashlib.sha256(b"".join(sorted(triangles))).hexdigest()


def build_piece(name, inputs, materials):
    path = destination + "/" + name
    if create:
        assert not assets.does_asset_exist(path)
        mesh = assets.duplicate_asset(inputs[0].get_path_name(), path)
        assert mesh
        for lod, source in enumerate(inputs[1:], start=1):
            assert editor.set_lod_from_static_mesh(mesh, lod, source, 0, True) == lod
        slots = slot_names(mesh)
        assert len(slots) == len(set(slots)), (name, slots)
        for index, slot in enumerate(slots):
            mesh.set_material(index, materials[slot])
        # The three imported LODs can share the default material object before
        # binding. Keep semantic section assignments from each source mesh.
        for lod, source in enumerate(inputs):
            names = slot_names(source)
            for section in range(source.get_num_sections(0)):
                semantic = names[editor.get_lod_material_slot(source, 0, section)]
                editor.set_lod_material_slot(mesh, slots.index(semantic), lod, section)
        assert assets.save_loaded_asset(mesh, False)
    mesh = ue.load_asset(path)
    assert isinstance(mesh, ue.StaticMesh) and editor.get_lod_count(mesh) == len(inputs)
    return mesh


def verify_piece(mesh, rows, inputs, materials):
    slots = slot_names(mesh)
    levels = []
    assert not mesh.get_editor_property("nanite_settings").get_editor_property("enabled")
    assert editor.get_simple_collision_count(mesh) == 0
    for lod, (row, source) in enumerate(zip(rows, inputs)):
        names = slot_names(source)
        sections = []
        counts = {}
        assert mesh.get_num_sections(lod) == source.get_num_sections(0)
        if len(inputs) == 3:
            build = editor.get_lod_build_settings(mesh, lod)
            assert not build.recompute_normals and not build.recompute_tangents and build.use_high_precision_tangent_basis
        for section in range(mesh.get_num_sections(lod)):
            semantic = names[editor.get_lod_material_slot(source, 0, section)]
            slot = editor.get_lod_material_slot(mesh, lod, section)
            assert slots[slot] == semantic and mesh.get_material(slot) == materials[semantic], (mesh, lod, section, semantic)
            count, signature = geometry(mesh, lod, section)
            assert (count, signature) == geometry(source, 0, section), (mesh, lod, section, "geometry")
            counts[semantic] = counts.get(semantic, 0) + count
            sections.append(dict(slot=semantic, material=mesh.get_material(slot).get_path_name(), triangles=count, geometry=signature))
        assert counts == row["counts"], (mesh, lod, counts, row["counts"])
        levels.append(sections)
    return levels


def main():
    materials = {n: ue.load_asset(p) for n, p in plan["materials"].items()}
    assert all(isinstance(m, ue.MaterialInstanceConstant) and m.get_name() == n for n, m in materials.items())
    for name in ("MI_W01_MoonRegolith", "MI_W01_MinePitRock", "MI_W03_DumpRock"):
        assert ue.MaterialEditingLibrary.get_material_instance_scalar_parameter_value(materials[name], "UseMasks") == 0
    map_path = destination + "/MiningTerrain"
    world = ue.EditorLoadingAndSavingUtils.new_blank_map(False) if create else ue.EditorLoadingAndSavingUtils.load_map(map_path)
    assert world
    actors = {a.get_actor_label(): a for a in ue.EditorLevelLibrary.get_all_level_actors() if a.get_actor_label().startswith("SM_W03_")}
    if not create:
        assert set(actors) == set(plan["pieces"])
    for name, rows in plan["pieces"].items():
        inputs = [ue.load_asset(row["source"]) for row in rows]
        assert all(isinstance(source, ue.StaticMesh) for source in inputs)
        mesh = build_piece(name, inputs, materials)
        levels = verify_piece(mesh, rows, inputs, materials)
        if create:
            actor = ue.EditorLevelLibrary.spawn_actor_from_class(ue.StaticMeshActor, ue.Vector(0, 0, 0))
            actor.set_actor_label(name)
            component = actor.static_mesh_component
            component.set_static_mesh(mesh)
            component.set_collision_profile_name("NoCollision")
            component.set_collision_enabled(ue.CollisionEnabled.NO_COLLISION)
            component.set_editor_property("generate_overlap_events", False)
        else:
            actor = actors[name]
            component = actor.static_mesh_component
        assert component.static_mesh == mesh and component.get_collision_enabled() == ue.CollisionEnabled.NO_COLLISION
        assert not component.get_editor_property("generate_overlap_events") and len(component.get_editor_property("override_materials")) == 0
        assert actor.get_actor_location().length() == 0 and actor.get_actor_scale3d() == ue.Vector(1, 1, 1)
        result["pieces"].append(dict(unit=name, asset=mesh.get_path_name(), lods=levels))
    if create:
        assert ue.EditorLoadingAndSavingUtils.save_map(world, map_path)
    result.update(passed=True, level=map_path)


try:
    main()
except Exception:
    result["error"] = traceback.format_exc()
    raise
finally:
    (work / (phase + ".json")).write_text(json.dumps(result, indent=2), encoding="utf-8")
