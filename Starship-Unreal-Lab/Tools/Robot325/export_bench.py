"""Read the installed K-01 bench and floor triangles. Run as a NullRHI Python commandlet."""
import gzip
import json
from pathlib import Path
import unreal

root = Path(unreal.Paths.project_dir()).resolve()
out = root / 'Automation/Evidence/RobotBench325'
out.mkdir(parents=True, exist_ok=True)
level = '/Game/Wayfarer/Maps/WayfarerPlay'
assert unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).load_level(level)
lo = (-910, 55, -5)
hi = (-765, 220, 209)


def intersects(low, high):
    return all(a <= b and c <= d for a, b, c, d in zip(low, hi, lo, high))

def xyz(v):
    return (v.x, v.y, v.z)


pieces = []
for actor in unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors():
    if not str(actor.get_folder_path()).startswith('Kestrel/'):
        continue
    for component in actor.get_components_by_class(unreal.StaticMeshComponent):
        mesh = component.static_mesh
        if not mesh or not component.is_visible() or component.get_editor_property('hidden_in_game'):
            continue
        center, ext, _ = unreal.SystemLibrary.get_component_bounds(component)
        if not intersects(xyz(center - ext), xyz(center + ext)):
            continue
        transform = component.get_world_transform()
        tris = []
        for section in range(mesh.get_num_sections(0)):
            vertices, ids, _, _, _ = unreal.ProceduralMeshLibrary.get_section_from_static_mesh(mesh, 0, section)
            vertices = [xyz(transform.transform_location(v)) for v in vertices]
            for i in range(0, len(ids), 3):
                face = [vertices[j] for j in ids[i:i + 3]]
                if intersects(list(map(min, zip(*face))), list(map(max, zip(*face)))):
                    tris.append(face)
        if tris:
            pieces.append(dict(label=actor.get_actor_label(), asset=mesh.get_path_name(), triangles=tris))
assert any('part_01608' in p['asset'] for p in pieces), 'service module missing from active map'
assert any('part_00760' in p['asset'] for p in pieces), 'shop floor missing from active map'
with gzip.open(out / 'station-triangles.json.gz', 'wt', encoding='utf8') as f:
    json.dump(pieces, f, separators=(',', ':'))
unreal.log(f'MAIN325 read {len(pieces)} map components; no packages saved')
