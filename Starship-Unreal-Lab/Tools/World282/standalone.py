"""Open the assembled terrain without access to the standalone LOD input packages."""
import json
import os
from pathlib import Path
import traceback

import unreal as ue

work = Path(__file__).resolve().parent
assert work.parent.name == "Input282" and work.parent.parent == Path(ue.Paths.project_dir()).resolve()
assert os.environ.get("WAYFARER_MINE_ASSEMBLY") == "MAIN282"
expected = json.loads((work / "reopen.json").read_text(encoding="utf-8"))
plan = json.loads((work / "plan.json").read_text(encoding="utf-8"))
assert expected["passed"] and work.parent.parent == Path(os.environ["TEMP"]) / "WayfarerRuntimeBuild/20261029-200714-340daa6c"
editor = ue.get_default_object(ue.StaticMeshEditorSubsystem)
result = dict(passed=False, pieces=[])
try:
    map_path = expected["level"]
    assert ue.EditorLoadingAndSavingUtils.load_map(map_path)
    actors = {a.get_actor_label(): a for a in ue.get_editor_subsystem(ue.EditorActorSubsystem).get_all_level_actors()}
    registry = ue.AssetRegistryHelpers.get_asset_registry()
    inputs = {row["source"] for rows in plan["pieces"].values() for row in rows}
    dependencies = ue.AssetRegistryDependencyOptions(include_hard_package_references=True, include_soft_package_references=True)
    for piece in expected["pieces"]:
        actor = actors[piece["unit"]]
        component = actor.static_mesh_component
        mesh = component.static_mesh
        assert mesh.get_path_name() == piece["asset"] and component.get_collision_enabled() == ue.CollisionEnabled.NO_COLLISION
        assert editor.get_lod_count(mesh) == len(piece["lods"])
        refs = {str(ref) for ref in registry.get_dependencies(piece["asset"].split(".")[0], dependencies)}
        assert not refs.intersection(inputs), (piece["unit"], refs.intersection(inputs))
        for lod, sections in enumerate(piece["lods"]):
            assert mesh.get_num_sections(lod) == len(sections)
            assert mesh.get_num_triangles(lod) == sum(section["triangles"] for section in sections)
            for i, section in enumerate(sections):
                mat = mesh.get_material(editor.get_lod_material_slot(mesh, lod, i))
                assert mat.get_path_name() == section["material"]
                assert mat.get_path_name().split(".")[0] in refs, (piece["unit"], section["slot"], refs)
        result["pieces"].append(piece["unit"])
    result["passed"] = len(result["pieces"]) == 10
except Exception:
    result["error"] = traceback.format_exc()
    raise
finally:
    (work / "standalone.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
