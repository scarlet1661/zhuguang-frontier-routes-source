"""Build the private berth projector receiver in the isolated Unreal art host."""
import gc
import json
import hashlib
import os
from pathlib import Path
import shutil

import unreal as u

lab = Path(os.environ["WF_DECK_LAB"])
out = Path(os.environ["WF_VISUAL_STUDY_DIR"])
phase = os.environ["WF_DECK_PHASE"]
creating = phase == "import"
assert phase in ("import", "reopen")
assert Path(u.Paths.project_dir()).resolve() == (lab/"Automation/Work/Release382Assets").resolve()
assert "-nullrhi" in u.SystemLibrary.get_command_line().lower()
spec = json.loads((out/"optics.json").read_bytes())
folder = "/Game/Wayfarer/K01BerthOptics/"
lib = u.EditorAssetLibrary
edit = u.MaterialEditingLibrary
prop = u.MaterialProperty
tex_name = "T_K01_BerthStarSlide"


def path(obj):
    return obj.get_path_name().split(".")[0]


def save(obj):
    assert lib.save_loaded_asset(obj, False), path(obj)


def duplicate(original, name):
    target = folder + name
    if creating:
        assert not lib.does_asset_exist(target) and lib.duplicate_asset(path(original), target), target
    obj = lib.load_asset(target)
    assert obj, target
    return obj


def node(mat, kind, **values):
    expr = edit.create_material_expression(mat, kind)
    for key, value in values.items():
        expr.set_editor_property(key, value)
    return expr


def wire(src, output, dst, pin):
    assert edit.connect_material_expressions(src, output, dst, pin), (src, output, dst, pin)


def input_to(mat, attribute):
    prev = edit.get_material_property_input_node(mat, attribute)
    if prev:
        pin = str(edit.get_material_property_input_node_output_name(mat, attribute))
        return prev, "" if pin in ("None", "NAME_None") else pin


def custom(mat, title, source, inputs):
    expr = node(mat, u.MaterialExpressionCustom, description=title, code=source,
                output_type=u.CustomMaterialOutputType.CMOT_FLOAT3)
    pins = []
    for key in inputs:
        pin = u.CustomInput()
        pin.set_editor_property("input_name", key)
        pins.append(pin)
    expr.set_editor_property("inputs", pins)
    for key, (src, output) in inputs.items():
        wire(src, output, expr, key)
    return expr


def vec(values):
    return "float3(" + ",".join(format(float(x), ".8f") for x in values) + ")"


def add_projection(mat, texture, chart):
    ps = u.MaterialPositionTransformSource
    local = node(mat, u.MaterialExpressionTransformPosition,
                 transform_source_type=ps.TRANSFORMPOSSOURCE_WORLD, transform_type=ps.TRANSFORMPOSSOURCE_LOCAL)
    wire(node(mat, u.MaterialExpressionWorldPosition), "", local, "")
    centre, normal, pivot, lens = (vec(chart[k]) for k in ("centre", "normal", "pivot", "lens"))
    u_axis, v_axis = (vec(chart[k]) for k in ("axisU", "axisV"))
    width, height = chart["span"]
    coords = custom(mat, "Fixed bedside lens to painted ceiling",
        f"float3 q=P+{pivot}; float3 ray=q-{lens}; float3 n={normal}; "
        f"float k=dot({centre}-{lens},n)/min(dot(ray,n),-0.001); "
        f"float3 d=({lens}+ray*k)-{centre}; "
        f"return float3(0.5+dot(d,{u_axis})/{width:.6f},0.5+dot(d,{v_axis})/{height:.6f},"
        f"1-smoothstep(0.5,2.0,abs(dot(q-{centre},n))));", {"P": (local, "")})
    mask = node(mat, u.MaterialExpressionComponentMask, r=True, g=True)
    wire(coords, "", mask, "")
    tex = node(mat, u.MaterialExpressionTextureSample, texture=texture,
               sampler_type=u.MaterialSamplerType.SAMPLERTYPE_MASKS)
    wire(mask, "", tex, "UVs")
    original = input_to(mat, prop.MP_EMISSIVE_COLOR)
    light = custom(mat, "Starlight on the original enamel",
        "float scatter=0.74+0.26*saturate(dot(Paint,float3(.2126,.7152,.0722))*4); "
        "return Coords.b*scatter*(Bands.r*float3(.050,.209,.225)"
        "+Bands.g*float3(.76,.84,.82)+Bands.b*float3(.62,.265,.062));",
        {"Coords": (coords, ""), "Bands": (tex, "RGB"), "Paint": input_to(mat, prop.MP_BASE_COLOR)})
    if original:
        add = node(mat, u.MaterialExpressionAdd)
        wire(*original, add, "A")
        wire(light, "", add, "B")
        light = add
    assert edit.connect_material_property(light, "", prop.MP_EMISSIVE_COLOR)
    edit.recompile_material(mat)
    save(mat)


def build_and_read():
    if creating:
        task = u.AssetImportTask()
        task.filename = str(out/(tex_name+".png"))
        task.destination_path, task.destination_name, task.automated = folder.rstrip("/"), tex_name, True
        u.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
        assert len(task.imported_object_paths) == 1
    texture = lib.load_asset(folder + tex_name)
    assert texture
    if creating:
        for k, v in dict(srgb=False, compression_no_alpha=True, compression_settings=u.TextureCompressionSettings.TC_MASKS,
                         address_x=u.TextureAddress.TA_CLAMP, address_y=u.TextureAddress.TA_CLAMP).items():
            texture.set_editor_property(k, v)
        save(texture)
    assert texture.blueprint_get_size_x() == texture.blueprint_get_size_y() == 1024 and not texture.srgb
    roof = lib.load_asset(spec["asset"])
    base = lib.load_asset("/Game/Wayfarer/Materials/Instances/MI_mat_0231")
    assert roof and base and len(roof.static_materials) == 1
    parent = duplicate(base.parent, "M_K01_BerthOptics")
    instance = duplicate(base, "MI_K01_BerthCeiling")
    if creating:
        assert roof.get_material(0) == base
        add_projection(parent, texture, spec)
        edit.set_material_instance_parent(instance, parent)
        edit.update_material_instance(instance)
        save(instance)
        roof.set_material(0, instance)
        save(roof)
    assert roof.get_material(0) == instance and instance.parent == parent
    for att in (prop.MP_BASE_COLOR, prop.MP_ROUGHNESS, prop.MP_METALLIC, prop.MP_NORMAL,
                prop.MP_AMBIENT_OCCLUSION, prop.MP_WORLD_POSITION_OFFSET):
        a, b = input_to(base.parent, att), input_to(parent, att)
        assert bool(a) == bool(b) and (not a or (a[0].get_name(), a[1]) == (b[0].get_name(), b[1])), str(att)
    for name in edit.get_texture_parameter_names(base):
        assert edit.get_material_instance_texture_parameter_value(base,name) == edit.get_material_instance_texture_parameter_value(instance,name)
    for name in edit.get_scalar_parameter_names(base):
        assert edit.get_material_instance_scalar_parameter_value(base,name) == edit.get_material_instance_scalar_parameter_value(instance,name)
    for name in edit.get_vector_parameter_names(base):
        assert edit.get_material_instance_vector_parameter_value(base,name) == edit.get_material_instance_vector_parameter_value(instance,name)
    emission = edit.get_material_property_input_node(parent, prop.MP_EMISSIVE_COLOR)
    assert emission
    return dict(roof=path(roof), private=path(instance), parent=path(parent), original=path(base),
                slide=path(texture), emission=emission.get_class().get_name())


result = build_and_read()
if creating:
    # Preserve the native packages as authored. Acceptance is a new process reopening them.
    saved = {}
    for name in (result["roof"],result["private"],result["parent"],result["slide"]):
        rel = Path("Content")/(name[6:]+".uasset")
        source = Path(u.Paths.project_dir()).resolve()/rel
        dest = out/"native"/rel
        dest.parent.mkdir(parents=True,exist_ok=True)
        shutil.copy2(source,dest)
        saved[rel.as_posix()] = hashlib.sha256(dest.read_bytes()).hexdigest()
    (out/"receiver-saved.json").write_text(json.dumps(saved,indent=2),encoding="utf8")
gc.collect()
(out/("optics-"+phase+".json")).write_text(json.dumps(result, indent=2), encoding="utf8")
