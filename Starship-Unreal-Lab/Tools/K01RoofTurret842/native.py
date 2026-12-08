"""Import and reopen the four independently articulated K-01 turret display meshes."""
import json
import os
from pathlib import Path
import unreal as ue

dest = Path(os.environ['WF_TURRET842_DIR']).resolve()
lab = Path(os.environ['WF_EXTERIOR_LAB']).resolve()
phase = os.environ['WF_EXTERIOR_PHASE']
assert dest.parent == lab/'Automation/Evidence/K01RoofTurret842/assets'
assert Path(ue.Paths.project_dir()).resolve() == lab/'Automation/Work/Release382Assets'
assert '-nullrhi' in ue.SystemLibrary.get_command_line().lower() and phase in ('import','reopen')
lib = ue.EditorAssetLibrary
sub = ue.get_default_object(ue.StaticMeshEditorSubsystem)
recipe = json.loads((dest/'recipe.json').read_bytes())


def import_display(row):
    ui = ue.FbxImportUI()
    ui.automated_import_should_detect_type = False
    ui.mesh_type_to_import = ue.FBXImportType.FBXIT_STATIC_MESH
    ui.import_as_skeletal = ui.import_materials = ui.import_textures = False
    opts = ui.static_mesh_import_data
    opts.convert_scene = opts.convert_scene_unit = opts.combine_meshes = opts.transform_vertex_to_absolute = True
    opts.auto_generate_collision = opts.generate_lightmap_u_vs = opts.remove_degenerates = False
    opts.normal_import_method = ue.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS
    job = ue.AssetImportTask()
    job.filename = row['fbx']
    job.destination_path, job.destination_name = row['asset'].rsplit('/',1)
    job.automated, job.options, job.factory = True, ui, ue.FbxFactory()
    ue.AssetToolsHelpers.get_asset_tools().import_asset_tasks([job])
    assert list(job.imported_object_paths) == [row['asset']+'.'+job.destination_name]


def check(row):
    if phase == 'import':
        import_display(row)
    mesh = lib.load_asset(row['asset'])
    assert mesh and mesh.get_num_lods() == 1
    slots = [str(slot.get_editor_property('imported_material_slot_name')) for slot in mesh.static_materials]
    assert slots == row['slots'], (row['asset'], slots, row['slots'])
    if phase == 'import':
        for index, slot in enumerate(slots):
            material = lib.load_asset(row['slotAssets'][slot])
            assert material
            mesh.set_material(index,material)
        mesh.set_editor_property('allow_cpu_access', True)
        assert lib.save_loaded_asset(mesh, False)
    bindings = {slot:mesh.get_material(i).get_path_name().split('.')[0] for i, slot in enumerate(slots)}
    assert bindings == row['slotAssets'] and mesh.get_editor_property('allow_cpu_access')
    points, counts = [], {}
    for i in range(mesh.get_num_sections(0)):
        vertices, indices, *_ = ue.ProceduralMeshLibrary.get_section_from_static_mesh(mesh,0,i)
        slot = slots[sub.get_lod_material_slot(mesh,0,i)]
        counts[slot] = counts.get(slot,0)+len(indices)//3
        points.extend((v.x,v.y,v.z) for v in vertices)
    assert counts == row['sectionTriangles'] and sum(counts.values()) == row['triangles'], (row['asset'], counts)
    extents = [[op(p[i] for p in points) for i in range(3)] for op in (min,max)]
    assert max(abs(a-b) for actual, wanted in zip(extents,row['boundsLocalCm']) for a,b in zip(actual,wanted)) < .2
    witness = [min(max(abs(a-b) for a,b in zip(vertex,ref)) for vertex in points) for ref in row['orientationWitnessesLocalCm']]
    assert len(witness) >= 3 and max(witness) < .05, (row['asset'],witness)
    assert sub.get_num_uv_channels(mesh,0) == row['uvChannels'] and sub.get_simple_collision_count(mesh) == 0
    return dict(asset=row['asset'],triangles=sum(counts.values()),slots=slots,bindings=bindings,
                sections=counts,boundsLocalCm=extents,axesErrorCm=witness,uvChannels=row['uvChannels'],simpleCollision=0)


results = {key:check(row) for key,row in recipe['rows'].items()}
(dest/(phase+'.json')).write_text(json.dumps(results,indent=2),encoding='utf8')
