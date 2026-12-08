"""A private berth material reusing the already installed deck texture pair."""
import json, os
from pathlib import Path
import unreal as u

L = Path(os.environ['WF561_LAB'])
H = L / 'Automation/Work/Release382Assets'
E = L / 'Automation/Evidence/Surface577/pad-material/native-r7'
phase = os.environ['WF561_PHASE']
assert phase in ('create', 'reload')
assert Path(u.Paths.project_dir()).resolve() == H.resolve()
assert '-nullrhi' in u.SystemLibrary.get_command_line().lower()
F = '/Game/World428/PadSurface577'
lib, edit = u.EditorAssetLibrary, u.MaterialEditingLibrary
tools = u.AssetToolsHelpers.get_asset_tools()
bc = u.load_asset('/Game/World428/Finish561/Textures/T_W10_Deck_BC')
orm = u.load_asset('/Game/World428/Finish561/Textures/T_W10_Deck_ORM')
assert bc and orm and bc.srgb and not orm.srgb
assert orm.compression_settings == u.TextureCompressionSettings.TC_MASKS

# Engine Cube's top UV axes are measured here; no vertex or collision is edited.
cube = u.load_asset('/Engine/BasicShapes/Cube')
cpu_access = cube.get_editor_property('allow_cpu_access')
cube.set_editor_property('allow_cpu_access', True)
vs, ix, ns, uv, _ = u.ProceduralMeshLibrary.get_section_from_static_mesh(cube, 0, 0)
cube.set_editor_property('allow_cpu_access', cpu_access)  # No save of the engine asset.
top = list({(v.x,v.y,v.z,t.x,t.y):(v,t) for v,n,t in zip(vs,ns,uv) if n.z > .99}.values())
# UE 5.8's Cube has a 3 x 3 vertex grid on each face, not four corners.
assert len(top)==9 and len(vs)==54 and len(ix)==144
assert all(abs(v.x-(t.x-.5)*100)<1e-5 and abs(v.y-(t.y-.5)*100)<1e-5 and abs(v.z-50)<1e-5 for v,t in top)
scale = [14000. / 2400., 12000. / 2400.]

if phase == 'create':
    assert not lib.does_directory_exist(F)
    m = tools.create_asset('M_W14_Berth', F, u.Material, u.MaterialFactoryNew())
    make = lambda cls: edit.create_material_expression(m, cls)
    coord = make(u.MaterialExpressionTextureCoordinate)
    coord.set_editor_property('u_tiling', scale[0])
    coord.set_editor_property('v_tiling', scale[1])
    color = make(u.MaterialExpressionTextureSample); color.set_editor_property('texture', bc)
    data = make(u.MaterialExpressionTextureSample); data.set_editor_property('texture', orm)
    data.set_editor_property('sampler_type', u.MaterialSamplerType.SAMPLERTYPE_MASKS)
    tint = make(u.MaterialExpressionVectorParameter)
    tint.set_editor_property('parameter_name', 'Tint')
    tint.set_editor_property('default_value', u.LinearColor(.5, .5, .5, 1))
    product = make(u.MaterialExpressionMultiply)
    for texture in (color, data):
        assert edit.connect_material_expressions(coord, '', texture, 'UVs')
    assert edit.connect_material_expressions(color, 'RGB', product, 'A')
    assert edit.connect_material_expressions(tint, '', product, 'B')
    for expression, output, prop in ((product, '', u.MaterialProperty.MP_BASE_COLOR),
        (data, 'R', u.MaterialProperty.MP_AMBIENT_OCCLUSION),
        (data, 'G', u.MaterialProperty.MP_ROUGHNESS),
        (data, 'B', u.MaterialProperty.MP_METALLIC)):
        assert edit.connect_material_property(expression, output, prop)
    edit.recompile_material(m); assert lib.save_loaded_asset(m, False)
    mi = tools.create_asset('MI_W14_Berth', F, u.MaterialInstanceConstant, u.MaterialInstanceConstantFactoryNew())
    edit.set_material_instance_parent(mi, m)
    edit.set_material_instance_vector_parameter_value(mi, 'Tint', u.LinearColor(.5, .5, .5, 1))
    edit.update_material_instance(mi); assert lib.save_loaded_asset(mi, False)

m = u.load_asset(F + '/M_W14_Berth'); mi = u.load_asset(F + '/MI_W14_Berth')
assert m and mi and mi.parent == m and m.get_editor_property('blend_mode') == u.BlendMode.BLEND_OPAQUE
assert not m.get_editor_property('two_sided')
t = edit.get_material_instance_vector_parameter_value(mi, 'Tint')
assert abs(t.r-.5) < 1e-6 and t.r == t.g == t.b
nodes = {}
def walk(node):
    if node is None or node.get_path_name() in nodes: return
    nodes[node.get_path_name()] = node
    for child in edit.get_inputs_for_material_expression(m,node): walk(child)
for prop in (u.MaterialProperty.MP_BASE_COLOR,u.MaterialProperty.MP_AMBIENT_OCCLUSION,u.MaterialProperty.MP_ROUGHNESS,u.MaterialProperty.MP_METALLIC):
    walk(edit.get_material_property_input_node(m,prop))
textures = sorted(n.get_editor_property('texture').get_path_name() for n in nodes.values() if isinstance(n,u.MaterialExpressionTextureSample))
assert textures == sorted(x.get_path_name() for x in (bc, orm))
coords = [n for n in nodes.values() if isinstance(n,u.MaterialExpressionTextureCoordinate)]
assert len(coords)==1
assert abs(coords[0].get_editor_property('u_tiling')-scale[0])<1e-6 and abs(coords[0].get_editor_property('v_tiling')-scale[1])<1e-6
roughness = edit.get_material_property_input_node(m,u.MaterialProperty.MP_ROUGHNESS)
assert isinstance(roughness,u.MaterialExpressionTextureSample) and roughness.texture==orm
assert all(edit.get_material_property_input_node(m,p)==roughness for p in (u.MaterialProperty.MP_AMBIENT_OCCLUSION,u.MaterialProperty.MP_METALLIC))
assert not edit.get_material_property_input_node(m, u.MaterialProperty.MP_WORLD_POSITION_OFFSET)
assert not edit.get_material_property_input_node(m, u.MaterialProperty.MP_EMISSIVE_COLOR)
result = dict(passed=True, phase=phase, material=m.get_path_name(), instance=mi.get_path_name(),
    textures=textures, cubeTop=[dict(position=[v.x,v.y,v.z], uv=[t.x,t.y]) for v,t in top],
    tiling=scale, tileCm=2400, plateCm=600, tint=[t.r,t.g,t.b],
    noGeometryChanges=True, noCollisionChanges=True, noNewTextures=True,
    installed=False, gpuVerified=False)
(E / (phase+'.json')).write_bytes((json.dumps(result,indent=2)+'\n').encode())
