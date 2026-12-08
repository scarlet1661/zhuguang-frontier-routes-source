"""Read the selected native cavern back from the isolated editor before the normal cook."""
import json
import os
from pathlib import Path
import unreal as ue

lab=Path(os.environ['WF_CAVERN613_LAB'])
assert Path(ue.Paths.project_dir()).resolve()==lab/'Automation/Work/Release382Assets'
assert '-nullrhi' in ue.SystemLibrary.get_command_line().lower()
e=lab/'Automation/Evidence'
out=e/'Cavern615/assets'
old=json.loads((e/'RockStation613/author-p0/launch-channel/launch-reopen.json').read_bytes())
phase=os.environ['WF_CAVERN_PHASE']
assert phase in ('bind','reopen')
mesh=ue.load_asset(old['asset'])
mi=ue.load_asset('/Game/World428/RockStation614/MI_CavernNaturalPhoto')
assert mesh and mi
if phase=='bind':
    assert mesh.get_material(0).get_name()=='MI_CavernNatural'
    mesh.set_material(0,mi)
    assert ue.EditorAssetLibrary.save_loaded_asset(mesh,False)
assert mesh.get_material(0)==mi and mesh.get_material(1).get_name()=='MI_CavernCut'
assert mi.parent.get_name()=='M_CavernFabricPhoto'
assert ue.MaterialEditingLibrary.get_material_instance_texture_parameter_value(mi,'Macro').get_name()=='T_CavernFabricPhoto'
assert mesh.get_editor_property('body_setup').get_editor_property('collision_trace_flag')==ue.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE
slots=[str(m.get_editor_property('imported_material_slot_name')) for m in mesh.static_materials]
counts=[len(ue.ProceduralMeshLibrary.get_section_from_static_mesh(mesh,0,i)[1])//3 for i in range(len(slots))]
assert slots==old['slots'] and counts==old['renderTriangles']==[12892,1380]
cuts=json.loads((e/'RockStation613/author-p0/rock-joint/check-join.json').read_bytes())
paths=[old['asset'],mi.get_path_name().split('.')[0],mi.parent.get_path_name().split('.')[0],
       '/Game/World428/RockStation614/T_CavernFabricPhoto',mesh.get_material(1).get_path_name().split('.')[0]]
for part in cuts.values():
    a=ue.load_asset(part['asset'])
    assert a.get_material(len(a.static_materials)-1)==mesh.get_material(1)
    assert a.get_editor_property('body_setup').get_editor_property('collision_trace_flag')==ue.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE
    paths.append(part['asset'])
assert len(set(paths))==9
(out/(phase+'.json')).write_text(json.dumps(dict(selectedFBX=old['fbxSHA'],triangles=counts,slots=slots,
    paths=paths,complexQueries=True),indent=2),'utf8')
