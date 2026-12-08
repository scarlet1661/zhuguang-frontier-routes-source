"""Read the two newly scoped casings and their two not-yet-inspected materials."""
import hashlib
import json
import os
from pathlib import Path

import unreal as u

L = Path(os.environ['WF577_LAB'])
H = L / 'Automation/Work/Release382Assets'
O = L / 'Automation/Evidence/Surface577/drive-material-native'
assert Path(u.Paths.project_dir()).resolve() == H.resolve()
assert '-nullrhi' in u.SystemLibrary.get_command_line().lower()
assert not (O / 'read.json').exists()
edit = u.MaterialEditingLibrary
pins = {}


def pin(obj):
    path = obj.get_path_name().split('.')[0]
    if path.startswith('/Game/'):
        rel = 'Content/' + path[6:] + '.uasset'
        original = hashlib.sha256((L / rel).read_bytes()).hexdigest()
        assert original == hashlib.sha256((H / rel).read_bytes()).hexdigest(), rel
        pins[rel] = original


materials = []
for name in ('0240', '0243'):
    mi = u.load_asset('/Game/Wayfarer/Materials/Instances/MI_mat_' + name)
    assert isinstance(mi, u.MaterialInstanceConstant)
    pin(mi)
    master = mi.parent
    assert isinstance(master, u.Material)
    pin(master)
    row = dict(instance=mi.get_path_name(), parent=master.get_path_name(),
        scalars={str(n): edit.get_material_instance_scalar_parameter_value(mi,n)
                 for n in edit.get_scalar_parameter_names(mi)}, textures={}, inputs={})
    for n in edit.get_texture_parameter_names(mi):
        tex = edit.get_material_instance_texture_parameter_value(mi,n)
        assert isinstance(tex, u.Texture2D)
        pin(tex)
        row['textures'][str(n)] = dict(path=tex.get_path_name(), srgb=tex.get_editor_property('srgb'),
            compression=str(tex.get_editor_property('compression_settings')),
            width=tex.blueprint_get_size_x(), height=tex.blueprint_get_size_y())
    for prop in ('BASE_COLOR','ROUGHNESS','METALLIC','NORMAL','EMISSIVE_COLOR'):
        node = edit.get_material_property_input_node(master,getattr(u.MaterialProperty,'MP_'+prop))
        row['inputs'][prop] = None if node is None else dict(name=node.get_name(),type=node.get_class().get_name())
    materials.append(row)
meshes = []
for pid in ('part_02511','part_02512'):
    mesh = u.load_asset('/Game/Wayfarer/Meshes/batch_013_' + pid)
    assert isinstance(mesh,u.StaticMesh)
    pin(mesh)
    slots = []
    for slot in mesh.get_editor_property('static_materials'):
        pin(slot.material_interface)
        slots.append(dict(slot=str(slot.material_slot_name),material=slot.material_interface.get_path_name()))
    assert [s['slot'] for s in slots] == ['mat_0240','mat_0238','mat_0243']
    meshes.append(dict(id=pid,asset=mesh.get_path_name(),slots=slots))
result=dict(task='MAIN577-drive-material',nativeExecuted=True,readOnly=True,assetsSaved=False,
    materials=materials,meshes=meshes,sourceHashes=pins,
    reusedSteelEvidence=str(L/'Automation/Evidence/Surface577/material-roles-native/read.json'),
    gpuVerified=False,personalSaveAccessed=False,
    limitation='Read installed assets from byte-identical isolated copies; not new GPU material acceptance or a live component override capture.')
(O/'read.json').write_bytes((json.dumps(result,ensure_ascii=False,indent=2)+'\n').encode('utf8'))
