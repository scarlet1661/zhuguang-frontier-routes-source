"""Re-aim the pre-existing bedside projector in the isolated host; keep the projected chart."""
import json
from pathlib import Path


def update(out, phase):
    import unreal as ue
    out = Path(out)
    assert Path(ue.Paths.project_dir()).resolve() == out.parents[3] / "Automation/Work/Release382Assets"
    study = out.parent
    previous = json.loads((study / "berth-header-plain-a/relocated-optics-reopen.json").read_bytes())
    reference = json.loads((study / "shelf-and-ceiling-a/projection-focus/reopen.json").read_bytes())
    original_origin = json.loads((study / "shelf-and-ceiling-a/optics.json").read_bytes())["lens"]
    lens = json.loads((out / "geometry.json").read_bytes())["newLensCm"]

    def literal(point):
        return "float3(" + ",".join(f"{n:.8f}" for n in point) + ")"

    source = reference["code"]
    assert source.count(literal(original_origin)) == 3
    current = source.replace(literal(original_origin), literal(previous["lensCm"]))
    revised = source.replace(literal(original_origin), literal(lens))
    edit = ue.MaterialEditingLibrary
    lib = ue.EditorAssetLibrary
    mat = lib.load_asset(reference["material"].split(".")[0])
    slide = lib.load_asset(reference["slide"].split(".")[0])
    nodes = [edit.get_material_property_input_node(mat, ue.MaterialProperty.MP_EMISSIVE_COLOR)]
    found = {}
    while nodes:
        node = nodes.pop()
        if node and node.get_path_name() not in found:
            found[node.get_path_name()] = node
            nodes.extend(edit.get_inputs_for_material_expression(mat, node))
    coords, = [n for n in found.values() if isinstance(n, ue.MaterialExpressionCustom)
               and n.get_editor_property("description") == "Fixed bedside lens to painted ceiling"]
    sampler, = [n for n in found.values() if isinstance(n, ue.MaterialExpressionTextureSample)
                and n.get_editor_property("texture") == slide]
    assert sampler.get_editor_property("sampler_type") == ue.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR
    if phase == "import":
        assert current != revised and coords.get_editor_property("code") == current
        coords.set_editor_property("code", revised)
        edit.recompile_material(mat)
        assert lib.save_loaded_asset(mat, False)
    assert coords.get_editor_property("code") == revised
    record = dict(previous, previousLensCm=previous["lensCm"], lensCm=lens)
    (out / f"relocated-optics-{phase}.json").write_text(json.dumps(record, indent=2), encoding="utf8")
    return record
