"""Aim the furnished Kestrel's existing ceiling projection from its standalone bookend lens."""
import json
from pathlib import Path


def update(out, phase):
    import unreal as ue

    out = Path(out)
    assert phase in ("import", "reopen")
    assert Path(ue.Paths.project_dir()).resolve() == out.parents[3] / "Automation/Work/Release382Assets"
    previous = json.loads((out.parent / "berth-shelf-fold-a/relocated-optics-reopen.json").read_bytes())
    master = json.loads((out.parent / "shelf-and-ceiling-a/projection-focus/reopen.json").read_bytes())
    lens = json.loads((out / "geometry.json").read_bytes())["newLensCm"]
    def literal(position):
        return "float3(" + ",".join(f"{v:.8f}" for v in position) + ")"
    old_lens = literal(previous["previousLensCm"])
    assert master["code"].count(old_lens) == 3
    original = master["code"].replace(old_lens, literal(previous["lensCm"]))
    revised = master["code"].replace(old_lens, literal(lens))
    assert revised != original
    edit = ue.MaterialEditingLibrary
    lib = ue.EditorAssetLibrary
    mat = lib.load_asset(master["material"].split(".")[0])
    slide = lib.load_asset(master["slide"].split(".")[0])
    nodes = [edit.get_material_property_input_node(mat, ue.MaterialProperty.MP_EMISSIVE_COLOR)]
    visited = {}
    while nodes:
        node = nodes.pop()
        if node is not None and node.get_path_name() not in visited:
            visited[node.get_path_name()] = node
            nodes.extend(edit.get_inputs_for_material_expression(mat, node))
    coordinates, = [n for n in visited.values() if isinstance(n, ue.MaterialExpressionCustom)
                    and n.get_editor_property("description") == "Fixed bedside lens to painted ceiling"]
    sampler, = [n for n in visited.values() if isinstance(n, ue.MaterialExpressionTextureSample)
                and n.get_editor_property("texture") == slide]
    assert sampler.get_editor_property("sampler_type") == ue.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR
    if phase == "import":
        assert coordinates.get_editor_property("code") == original
        coordinates.set_editor_property("code", revised)
        edit.recompile_material(mat)
        assert lib.save_loaded_asset(mat, False)
    assert coordinates.get_editor_property("code") == revised
    evidence = dict(previous, lensCm=lens, previousLensCm=previous["lensCm"])
    (out / f"relocated-optics-{phase}.json").write_text(json.dumps(evidence, indent=2), encoding="utf8")
    return evidence
