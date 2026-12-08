"""Re-aim the existing isolated berth slide from the shelf's relocated physical lens."""
import json
from pathlib import Path


def update(out, phase):
    import unreal as u

    out = Path(out)
    assert phase in ("import", "reopen")
    expected_host = out.parents[3] / "Automation/Work/Release382Assets"
    assert Path(u.Paths.project_dir()).resolve() == expected_host.resolve()
    old = out.parent / "shelf-and-ceiling-a"
    chart = json.loads((old / "optics.json").read_text("utf8"))
    record = json.loads((old / "projection-focus/reopen.json").read_text("utf8"))
    lens = json.loads((out / "geometry.json").read_text("utf8"))["newLensCm"]
    asset = u.EditorAssetLibrary
    edit = u.MaterialEditingLibrary
    mat = asset.load_asset(record["material"].split(".")[0])
    slide = asset.load_asset(record["slide"].split(".")[0])
    assert mat and slide

    todo = [edit.get_material_property_input_node(mat, u.MaterialProperty.MP_EMISSIVE_COLOR)]
    visited = {}
    while todo:
        node = todo.pop()
        if node is not None and node.get_path_name() not in visited:
            visited[node.get_path_name()] = node
            todo.extend(edit.get_inputs_for_material_expression(mat, node))
    coords, = [node for node in visited.values() if isinstance(node, u.MaterialExpressionCustom)
               and node.get_editor_property("description") == "Fixed bedside lens to painted ceiling"]
    sample, = [node for node in visited.values() if isinstance(node, u.MaterialExpressionTextureSample)
               and node.get_editor_property("texture") == slide]

    def hlsl(position):
        return "float3(" + ",".join(f"{axis:.8f}" for axis in position) + ")"

    source = record["code"]
    old_origin = hlsl(chart["lens"])
    assert source.count(old_origin) == 3 and old_origin != hlsl(lens)
    corrected = source.replace(old_origin, hlsl(lens))
    if phase == "import":
        assert coords.get_editor_property("code") == source
        coords.set_editor_property("code", corrected)
        edit.recompile_material(mat)
        assert asset.save_loaded_asset(mat, False)
    assert coords.get_editor_property("code") == corrected
    assert sample.get_editor_property("sampler_type") == u.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR
    result = dict(lensCm=lens, previousLensCm=chart["lens"], targetCentreCm=chart["centre"],
                  targetSpanCm=record["span"], receiver=chart["asset"], slide=record["slide"])
    (out / f"relocated-optics-{phase}.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf8")
    return result

