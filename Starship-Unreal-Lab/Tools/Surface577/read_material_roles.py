"""Read installed seal/metal/glass assets from identical isolated copies. No save."""
import hashlib
import json
import os
from pathlib import Path

import unreal as u

L=Path(os.environ['WF577_LAB'])
H=L/'Automation/Work/Release382Assets'
O=L/'Automation/Evidence/Surface577/material-roles-native'
assert Path(u.Paths.project_dir()).resolve()==H.resolve()
assert '-nullrhi' in u.SystemLibrary.get_command_line().lower()
assert not (O/'read.json').exists()
edit=u.MaterialEditingLibrary
pins={}
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()


def pin(obj):
    path=obj.get_path_name().split('.')[0]
    if not path.startswith('/Game/'):return
    rel='Content/'+path[6:]+'.uasset'
    assert sha(L/rel)==sha(H/rel),rel
    pins[rel]=sha(L/rel)


def tex_info(texture):
    pin(texture)
    return dict(path=texture.get_path_name(),srgb=texture.get_editor_property('srgb'),
                compression=str(texture.get_editor_property('compression_settings')))


materials=[]
for path in ['/Game/Wayfarer/Materials/Instances/MI_mat_'+n for n in ('0203','0230','0238','0244')]+['/Game/Wayfarer/Materials/M_Glass_TwoSided']:
    asset=u.load_asset(path);assert asset;pin(asset)
    row=dict(path=path)
    if isinstance(asset,u.MaterialInstanceConstant):
        row['scalars']={str(n):edit.get_material_instance_scalar_parameter_value(asset,n) for n in edit.get_scalar_parameter_names(asset)}
        row['textures']={str(n):tex_info(edit.get_material_instance_texture_parameter_value(asset,n)) for n in edit.get_texture_parameter_names(asset)}
        master=asset.parent;pin(master)
    else:master=asset
    assert isinstance(master,u.Material)
    row.update(parent=master.get_path_name(),blend=str(master.get_editor_property('blend_mode')),twoSided=master.get_editor_property('two_sided'))
    row['inputs']={}
    for name in ('BASE_COLOR','NORMAL','METALLIC','ROUGHNESS','OPACITY','REFRACTION'):
        node=edit.get_material_property_input_node(master,getattr(u.MaterialProperty,'MP_'+name))
        row['inputs'][name]=None if node is None else dict(name=node.get_name(),type=node.get_class().get_name())
    materials.append(row)
meshes=[]
for row in json.loads((O/'inputs.json').read_bytes())['meshes']:
    obj=u.load_asset(row['asset']);assert isinstance(obj,u.StaticMesh);pin(obj)
    slots=[]
    for slot in obj.get_editor_property('static_materials'):
        material=slot.material_interface;assert material;pin(material)
        slots.append(dict(slot=str(slot.material_slot_name),material=material.get_path_name()))
    meshes.append(dict(asset=row['asset'],slots=slots))
result=dict(task='MAIN577 material/lighting scope',readOnly=True,nativeExecuted=True,
            materials=materials,meshes=meshes,sourceHashes=pins,
            limitation='Installed asset settings and mesh slots, not a new runtime override audit or GPU appearance proof.',
            assetsSaved=False,personalSaveAccessed=False,gpuVerified=False)
(O/'read.json').write_bytes((json.dumps(result,ensure_ascii=False,indent=2)+'\n').encode())
