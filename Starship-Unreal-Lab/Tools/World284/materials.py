"""Create and reopen local-frame surface variants in the isolated Unreal host."""
import json
import os
from pathlib import Path
import traceback

import unreal as U

root = Path(U.Paths.project_dir()).resolve()
work = Path(__file__).resolve().parent
assert root == Path(os.environ["TEMP"]) / "WayfarerRuntimeBuild/20261029-200714-340daa6c"
assert work.parent == root / "Input284" and os.environ.get("WAYFARER_MATERIAL284") == "fixed"
assert "-nullrhi" in U.SystemLibrary.get_command_line().lower()
phase = os.environ["WAYFARER_MATERIAL_PHASE"]
assert phase in ("create", "reopen")
create = phase == "create"
dst = "/Game/World284/" + work.name
src = "/Game/Mining274/Materials/"
pond = "/Game/Wayfarer/Runtime/SurfacePorts162/AGP005B/Materials/MI_AGP005B_VPond"
library = U.MaterialEditingLibrary
assets = U.EditorAssetLibrary
properties = U.MaterialProperty
result = dict(passed=False, phase=phase, folder=dst, surfaces={}, pond={})


def variant(original, name):
    path = dst + "/" + name
    if create:
        assert not assets.does_asset_exist(path), path
        value = assets.duplicate_asset(original.get_path_name(), path)
    else:
        value = U.load_asset(path)
    assert value and value.get_path_name().startswith(path + ".")
    return value


def inputs(material, expression):
    names = library.get_material_expression_input_names(expression)
    values = library.get_inputs_for_material_expression(material, expression)
    return dict(zip(map(str, names), values))


def transform(material, source, source_output, cls, start, end):
    node = library.create_material_expression(material, cls)
    node.set_editor_property("transform_source_type", start)
    node.set_editor_property("transform_type", end)
    assert library.connect_material_expressions(source, source_output, node, "")
    return node


def check_transform(material, node, cls, start, end, predecessor):
    assert isinstance(node, cls)
    assert node.get_editor_property("transform_source_type") == start and node.get_editor_property("transform_type") == end
    assert list(inputs(material, node).values())[0] == predecessor


def parameters(mi):
    scalars = {str(n): library.get_material_instance_scalar_parameter_value(mi,n) for n in library.get_scalar_parameter_names(mi)}
    vectors = {}
    for n in library.get_vector_parameter_names(mi):
        v = library.get_material_instance_vector_parameter_value(mi,n)
        vectors[str(n)] = [v.r,v.g,v.b,v.a]
    textures = {str(n): library.get_material_instance_texture_parameter_value(mi,n).get_path_name() for n in library.get_texture_parameter_names(mi)}
    return dict(scalars=scalars, vectors=vectors, textures=textures)


def main():
    original = U.load_asset(src + "M_W03_Surface")
    old_shader = library.get_material_property_input_node(original, properties.MP_BASE_COLOR)
    nodes = inputs(original, old_shader)
    types = {"Position": U.MaterialExpressionWorldPosition, "Camera": U.MaterialExpressionCameraPositionWS, "GeometryNormal": U.MaterialExpressionVertexNormalWS}
    assert all(isinstance(nodes[k], t) for k,t in types.items())
    assert library.get_material_property_input_node(original,properties.MP_NORMAL) == old_shader
    target = variant(original,"M_W03_SurfaceLocal")
    shader = library.get_material_property_input_node(target,properties.MP_BASE_COLOR)
    ps = U.MaterialPositionTransformSource
    vs = U.MaterialVectorCoordTransformSource
    ve = U.MaterialVectorCoordTransform
    wp,lp = ps.TRANSFORMPOSSOURCE_WORLD,ps.TRANSFORMPOSSOURCE_LOCAL
    wv,lv = vs.TRANSFORMSOURCE_WORLD,vs.TRANSFORMSOURCE_LOCAL
    wout,lout = ve.TRANSFORM_WORLD,ve.TRANSFORM_LOCAL
    if create:
        sources = inputs(target,shader)
        for pin in ("Position","Camera"):
            local = transform(target,sources[pin],"",U.MaterialExpressionTransformPosition,wp,lp)
            assert library.connect_material_expressions(local,"",shader,pin)
        local_normal = transform(target,sources["GeometryNormal"],"",U.MaterialExpressionTransform,wv,lout)
        assert library.connect_material_expressions(local_normal,"",shader,"GeometryNormal")
        world_normal = transform(target,shader,"WorldNormal",U.MaterialExpressionTransform,lv,wout)
        assert library.connect_material_property(world_normal,"",properties.MP_NORMAL)
        library.recompile_material(target)
        assert assets.save_loaded_asset(target,False)
    new = inputs(target,shader)
    for pin,cls in types.items():
        tr = new[pin]
        parent = list(inputs(target,tr).values())[0]
        assert isinstance(parent,cls), pin
        if pin=="GeometryNormal":
            check_transform(target,tr,U.MaterialExpressionTransform,wv,lout,parent)
        else:
            check_transform(target,tr,U.MaterialExpressionTransformPosition,wp,lp,parent)
    out = library.get_material_property_input_node(target, properties.MP_NORMAL)
    check_transform(target,out,U.MaterialExpressionTransform,lv,wout,shader)
    assert shader.get_editor_property("code")==old_shader.get_editor_property("code")
    assert target.get_editor_property("tangent_space_normal") is False
    for name in ("MI_W01_MoonRegolith","MI_W01_MinePitRock","MI_W03_DumpRock"):
        old = U.load_asset(src+name)
        mi = variant(old,name+"_Local")
        if create:
            library.set_material_instance_parent(mi,target)
            assert assets.save_loaded_asset(mi,False)
        params = parameters(old)
        assert params==parameters(mi) and mi.get_editor_property("parent")==target
        assert len(params["textures"])==6 and params["scalars"]["UseMasks"]==0
        result["surfaces"][name]=dict(variant=mi.get_path_name(),parameters=params)
    original_pond=U.load_asset(pond)
    params=parameters(original_pond)
    assert abs(params["scalars"]["Roughness"]-.2)<1.e-5 and params["scalars"]["Metallic"]==0
    parent = original_pond.get_editor_property("parent")
    rough = library.get_material_property_input_node(parent,properties.MP_ROUGHNESS)
    assert isinstance(rough,U.MaterialExpressionScalarParameter) and str(rough.get_editor_property("parameter_name"))=="Roughness"
    result["pond"]["original"]=dict(asset=pond,parameters=params)
    for name,value in (("VPond_R35",.35),("VPond_R50",.50)):
        mi=variant(original_pond,name)
        if create:
            library.set_material_instance_scalar_parameter_value(mi,"Roughness",value)
            assert assets.save_loaded_asset(mi,False)
        actual=parameters(mi)
        assert abs(actual["scalars"]["Roughness"]-value)<1.e-5
        pristine=actual["scalars"].copy();pristine["Roughness"]=params["scalars"]["Roughness"]
        assert dict(actual,scalars=pristine)==params and mi.get_editor_property("parent")==parent
        result["pond"][name]=dict(asset=mi.get_path_name(),parameters=actual)
    result.update(passed=True,outputParent=target.get_path_name())


try:
    main()
except Exception:
    result["error"]=traceback.format_exc()
    raise
finally:
    (work/(phase+".json")).write_text(json.dumps(result,indent=2),"utf8")
