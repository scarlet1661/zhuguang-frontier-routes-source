"""Replace LOD0 of the cumulative crew desk using the material slots actually present in the FBX."""
import json
import os
from pathlib import Path

import unreal as ue

LAB = Path(__file__).resolve().parents[2]
OUT = LAB / "Automation/Evidence/K01Breakfast823"
STOCK = LAB / "Automation/Evidence/K01BeddingStudy/galley-dining-b"
PART = "part_00180"
lib = ue.EditorAssetLibrary
sub = ue.get_default_object(ue.StaticMeshEditorSubsystem)


def inspect(mesh):
    materials = [[str(s.material_slot_name), s.material_interface.get_path_name().split(".")[0]]
                 for s in mesh.static_materials]
    assert mesh.get_num_lods() == 1
    points, counts, assignments = [], [], []
    for i in range(mesh.get_num_sections(0)):
        verts, indices, *_ = ue.ProceduralMeshLibrary.get_section_from_static_mesh(mesh, 0, i)
        points.extend((v.x, v.y, v.z) for v in verts)
        counts.append(len(indices) // 3)
        assignments.append(materials[sub.get_lod_material_slot(mesh, 0, i)][0])
    return dict(materials=materials, sections=assignments, screens=[round(s,5) for s in sub.get_lod_screen_sizes(mesh)],
                collision=[sub.get_simple_collision_count(mesh),
                           str(mesh.get_editor_property("body_setup").get_editor_property("collision_trace_flag"))],
                lods=[dict(counts=counts, uv=sub.get_num_uv_channels(mesh,0),
                           bounds=[[round(f(p[k] for p in points),4) for k in range(3)] for f in (min,max)])])


def replace(mesh, row):
    ui = ue.FbxImportUI()
    ui.automated_import_should_detect_type = ui.import_as_skeletal = ui.import_materials = ui.import_textures = False
    ui.mesh_type_to_import = ue.FBXImportType.FBXIT_STATIC_MESH
    data = ui.static_mesh_import_data
    data.combine_meshes = data.convert_scene = data.convert_scene_unit = data.transform_vertex_to_absolute = True
    data.generate_lightmap_u_vs = data.auto_generate_collision = data.remove_degenerates = False
    data.normal_import_method = ue.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS
    task = ue.AssetImportTask()
    task.filename = str(OUT / "model-r2/fbx" / (mesh.get_name()+".fbx"))
    task.destination_path, task.destination_name = "/Game/K01Breakfast823Work", "Src_Desk"
    task.replace_existing = task.automated = True
    task.options, task.factory = ui, ue.FbxFactory()
    ue.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    assert len(task.imported_object_paths) == 1
    source = lib.load_asset(task.imported_object_paths[0])
    slots = list(source.static_materials)
    for i, slot in enumerate(slots):
        name = str(slot.get_editor_property("imported_material_slot_name"))
        mat = lib.load_asset(row["bindings"][name])
        assert mat and str(slot.material_slot_name) == name
        slot.set_editor_property("material_interface", mat)
        source.set_material(i, mat)
    source_info = inspect(source)
    assert dict(source_info["materials"]) == row["bindings"]
    mesh.set_editor_property("static_materials", slots)
    assert sub.set_lod_from_static_mesh(mesh, 0, source, 0, True) == 0
    mesh.set_editor_property("static_materials", slots)
    settings = sub.get_lod_build_settings(mesh, 0)
    settings.recompute_normals = settings.generate_lightmap_u_vs = settings.remove_degenerates = False
    settings.recompute_tangents = True
    sub.set_lod_build_settings(mesh, 0, settings)
    for i in range(source.get_num_sections(0)):
        source_geom = ue.ProceduralMeshLibrary.get_section_from_static_mesh(source, 0, i)
        dest_geom = ue.ProceduralMeshLibrary.get_section_from_static_mesh(mesh, 0, i)
        assert list(source_geom[0]) == list(dest_geom[0]) and list(source_geom[1]) == list(dest_geom[1])
        material = sub.get_lod_material_slot(source, 0, i)
        if sub.get_lod_material_slot(mesh, 0, i) != material:
            sub.set_lod_material_slot(mesh, material, 0, i)
    assert sub.set_lod_screen_sizes(mesh, [2.0])
    assert lib.save_loaded_asset(mesh, False)


def editor(phase):
    assert phase in ("import", "reopen")
    assert Path(ue.Paths.project_dir()).resolve() == LAB / "Automation/Work/Release382Assets"
    assert "-nullrhi" in ue.SystemLibrary.get_command_line().lower()
    row = json.loads((OUT / "model-r2/geometry.json").read_bytes())["assets"][PART]
    previous = json.loads((STOCK / "seat-b-fine/native-reopen.json").read_bytes())
    mesh = lib.load_asset(row["asset"])
    assert row["asset"] == previous["mesh"]
    if phase == "import":
        stock = inspect(mesh)
        assert stock["materials"] == previous["materials"] and stock["lods"][0]["counts"] == previous["sectionTriangles"]
        assert [p[0] for p in stock["materials"]] == row["sourceSlots"]
        assert sum(stock["lods"][0]["counts"]) == row["sourceTriangles"]
        (OUT / "stock.json").write_text(json.dumps(stock, indent=2), encoding="utf8")
        replace(mesh,row)
    stock = json.loads((OUT / "stock.json").read_bytes())
    info = inspect(mesh)
    assert dict(info["materials"]) == row["bindings"]
    counts = dict(zip(info["sections"],info["lods"][0]["counts"]))
    assert counts == row["sectionTrianglesBySlot"], (counts,row["sectionTrianglesBySlot"])
    assert sum(counts.values()) == row["triangles"]
    assert info["screens"] == stock["screens"] and info["collision"] == stock["collision"]
    assert info["lods"][0]["uv"] == stock["lods"][0]["uv"] == row["uvChannels"]
    assert info["lods"][0]["bounds"] == stock["lods"][0]["bounds"]
    (OUT / f"native-{phase}.json").write_text(json.dumps({PART:info},indent=2), encoding="utf8")


editor(os.environ["WF_BREAKFAST_PHASE"])
