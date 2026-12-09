"""Read every saved cockpit mesh of a later private round and its active material sections in a fresh UE process."""
import json
import os
import re
from pathlib import Path

import unreal


out = Path(os.environ["K01_NATIVE_OUT"])
host = (out / "host").resolve()
if not re.fullmatch(r"native-r(2[6-9]|[3-9]\d)[a-z]?", out.name) or Path(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())).resolve() != host:
    raise RuntimeError("Expected a private native-rNN project")
modules = json.loads((out / "runtime.json").read_bytes())["modules"]
imported = {r["name"]: r for r in json.loads((out / "native-import.json").read_bytes())["meshes"]}
catalog = json.loads((out / "materials-source.json").read_bytes())
objects = json.loads((out / "source-map.json").read_bytes())["objects"]
editor = unreal.get_default_object(unreal.StaticMeshEditorSubsystem)
library = unreal.EditorAssetLibrary
rows = []
for module in modules:
    asset = library.load_asset(module["asset"])
    if not isinstance(asset, unreal.StaticMesh) or asset.get_path_name() != module["asset"]:
        raise RuntimeError(module["asset"])
    expected = imported[module["name"]]
    box = asset.get_bounding_box()
    bounds = [[v.x, v.y, v.z] for v in (box.min, box.max)]
    slots = asset.get_editor_property("static_materials")
    actual = [asset.get_material(i).get_name() for i in range(len(slots))]
    indices = [editor.get_lod_material_slot(asset, 0, s) for s in range(asset.get_num_sections(0))]
    active = {actual[i] for i in indices}
    used = {"MI_" + catalog[finish]["code"][2:]
            for obj in objects if obj["module"] == module["name"]
            for finish, _, count in obj["primitiveRanges"] if count}
    if (asset.get_num_triangles(0) != expected["triangles"] or bounds != expected["boundsUE"]
            or asset.get_num_tex_coords(0) != expected["uvChannels"] or actual != expected["materials"]
            or active != used):
        raise RuntimeError(("Saved mesh differs from source or import", module["name"], active ^ used))
    row = dict(asset=asset.get_path_name(), name=module["name"], triangles=expected["triangles"],
               uvChannels=expected["uvChannels"], boundsUE=bounds, sections=indices, materials=actual)
    lod_count = asset.get_num_lods()
    lods = []
    for lod in range(lod_count):
        sections = []
        for section in range(asset.get_num_sections(lod)):
            buffers = unreal.ProceduralMeshLibrary.get_section_from_static_mesh(asset, lod, section)
            index_count = len(buffers[1])
            slot = editor.get_lod_material_slot(asset, lod, section)
            if index_count % 3 or not 0 <= slot < len(actual):
                raise RuntimeError(("Invalid native section", module["name"], lod, section))
            sections.append(dict(section=section, materialSlot=slot, material=actual[slot],
                                 triangles=index_count // 3))
            del buffers
        count = asset.get_num_triangles(lod)
        if sum(s["triangles"] for s in sections) != count:
            raise RuntimeError(("Readback differs from native LOD triangle count", module["name"], lod))
        lods.append(dict(lod=lod, triangles=count, sectionCount=len(sections), sections=sections))
    if not lods:
        raise RuntimeError(("No native LODs", module["name"]))
    row.update(lodCount=lod_count, lods=lods)
    rows.append(row)
bindings = {}
for name, maps in json.loads((out / "native-surface-bindings.json").read_bytes()).items():
    instance = library.load_asset("/Game/K01HelmNative/Materials/MI_" + catalog[name]["code"][2:])
    bound = {param: unreal.MaterialEditingLibrary.get_material_instance_texture_parameter_value(
        instance, param).get_name() for param in maps}
    if bound != maps:
        raise RuntimeError(("Saved finish differs", name, bound, maps))
    bindings[name] = bound
report = dict(passed=True, engine=unreal.SystemLibrary.get_engine_version(), modules=rows, finishes=bindings)
prepared = json.loads((out / "prepared.json").read_bytes())
report.update(source=prepared["source"], assemblySHA256=prepared["assemblySHA256"], geometry=prepared["geometry"])
(out / "native-reopened.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf8")
