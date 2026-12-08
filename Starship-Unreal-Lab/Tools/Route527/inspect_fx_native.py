import json,os
from pathlib import Path
import unreal as u
L=Path(os.environ['WF527_LAB']);O=Path(os.environ['WF527_FX_OUT']);H=L/'Automation/Work/Release382Assets'
assert Path(u.Paths.project_dir()).resolve()==H.resolve() and '-nullrhi' in u.SystemLibrary.get_command_line().lower()
ml=u.MaterialEditingLibrary;out={}
for name in ('M_FX_Sheath','M_FX_Streak'):
 m=u.load_asset('/Game/Flight237/Materials/'+name);assert m
 e=ml.get_material_property_input_node(m,u.MaterialProperty.MP_EMISSIVE_COLOR)
 w=ml.get_material_property_input_node(m,u.MaterialProperty.MP_WORLD_POSITION_OFFSET)
 out[name]=dict(blend=str(m.get_editor_property('blend_mode')),twoSided=m.get_editor_property('two_sided'),depthTest=not m.get_editor_property('disable_depth_test'),emissiveClass=e.get_class().get_name(),emissive=e.get_editor_property('code'),wpo=w.get_editor_property('code') if isinstance(w,u.MaterialExpressionCustom) else None)
mesh=u.load_asset('/Game/Flight237/Meshes/SM_FX_QuantumSheath');assert mesh
data=mesh.get_editor_property('asset_import_data')
out['mesh']=dict(boundsMin=[mesh.get_bounds().origin.x-mesh.get_bounds().box_extent.x,mesh.get_bounds().origin.y-mesh.get_bounds().box_extent.y,mesh.get_bounds().origin.z-mesh.get_bounds().box_extent.z],boundsMax=[mesh.get_bounds().origin.x+mesh.get_bounds().box_extent.x,mesh.get_bounds().origin.y+mesh.get_bounds().box_extent.y,mesh.get_bounds().origin.z+mesh.get_bounds().box_extent.z],vertexColorImport=str(data.get_editor_property('vertex_color_import_option')),normalImport=str(data.get_editor_property('normal_import_method')))
out['readOnly']=True
O.write_bytes((json.dumps(out,ensure_ascii=False,indent=2)+'\n').encode())
