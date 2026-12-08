"""Import the four MAIN604 liner parts into a private editor host and read each LOD."""
import json
import os
from pathlib import Path
import unreal as ue

lab = Path(os.environ["WF608_LAB"])
host = lab / "Automation/Work/Release382Assets"
out = Path(os.environ["WF608_OUT"])
phase = os.environ["WF608_PHASE"]
assert phase in ("create", "reopen")
assert Path(ue.Paths.project_dir()).resolve() == host.resolve()
assert "-nullrhi" in ue.SystemLibrary.get_command_line().lower()
package = Path(os.environ["WF608_PACKAGE"])
parts = json.loads((package / "data/replacement-map.json").read_bytes())["parts"]
folder = "/Game/Wayfarer/Inspection608/Liner"
library = ue.EditorAssetLibrary
meshes = ue.get_default_object(ue.StaticMeshEditorSubsystem)
if phase == "create":
    assert not library.does_directory_exist(folder)

def xyz(v):
    return [v.x, v.y, v.z]

report = {}
for part in parts:
    name = part["id"]
    path = folder + "/" + name
    slot = part["source"]["slots"][0]
    material = ue.load_asset(part["current"]["materials"][0])
    assert isinstance(material, ue.MaterialInterface)
    lods = part["candidate"]["lods"]
    if phase == "create":
        options = ue.FbxImportUI()
        for key, value in dict(automated_import_should_detect_type=False, import_as_skeletal=False,
                import_materials=False, import_textures=False, mesh_type_to_import=ue.FBXImportType.FBXIT_STATIC_MESH).items():
            options.set_editor_property(key, value)
        for key, value in dict(combine_meshes=False, auto_generate_collision=False, generate_lightmap_u_vs=False,
                import_uniform_scale=1.0, convert_scene=True, convert_scene_unit=True, force_front_x_axis=False,
                transform_vertex_to_absolute=True, remove_degenerates=False,
                normal_import_method=ue.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS).items():
            options.static_mesh_import_data.set_editor_property(key, value)
        task = ue.AssetImportTask()
        task.filename = str(package / lods[0]["fbx"])
        task.destination_path, task.destination_name = folder, name
        task.automated, task.options, task.factory = True, options, ue.FbxFactory()
        ue.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
        mesh = ue.load_asset(path)
        assert isinstance(mesh, ue.StaticMesh), path
        for i in (1, 2):
            assert meshes.import_lod(mesh, i, str(package / lods[i]["fbx"])) == i
        mesh.set_editor_property("allow_cpu_access", True)
        mesh.set_material(0, material)
        meshes.remove_collisions(mesh)
        for i in range(3):
            settings = meshes.get_lod_build_settings(mesh, i)
            settings.recompute_normals = False
            settings.recompute_tangents = True
            settings.use_full_precision_u_vs = True
            meshes.set_lod_build_settings(mesh, i, settings)
        threshold = min(.9, mesh.get_bounds().sphere_radius * 2.27545179 / 600.)
        assert meshes.set_lod_screen_sizes(mesh, [1., threshold, threshold * .5])
        assert library.save_loaded_asset(mesh, False)
    mesh = ue.load_asset(path)
    assert mesh.get_num_lods() == 3 and mesh.get_material(0) == material
    assert [str(s.get_editor_property("imported_material_slot_name")) for s in mesh.static_materials] == [slot]
    agg = mesh.get_editor_property("body_setup").get_editor_property("agg_geom")
    assert not any(len(agg.get_editor_property(k)) for k in ("box_elems","sphere_elems","sphyl_elems","convex_elems"))
    rows = []
    for i, lod in enumerate(lods):
        assert mesh.get_num_sections(i) == 1 and meshes.get_num_uv_channels(mesh, i) == 2
        vs, indices, ns, uv, ts = ue.ProceduralMeshLibrary.get_section_from_static_mesh(mesh, i, 0)
        assert len(indices) == lod["triangles"] * 3, (name, i, len(indices))
        rows.append(dict(lod=i, triangles=len(indices)//3))
        if phase == "reopen":
            rows[-1].update(positions=[xyz(v) for v in vs], indices=list(indices), normals=[xyz(v) for v in ns],
                            uv0=[[v.x, v.y] for v in uv], tangentX=[xyz(t.tangent_x) for t in ts])
    report[name] = dict(material=material.get_path_name(), slot=slot, screenSizes=list(meshes.get_lod_screen_sizes(mesh)), lods=rows)
(out / (phase + ".json")).write_text(json.dumps(report), encoding="utf-8")
