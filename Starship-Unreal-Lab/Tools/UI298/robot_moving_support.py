"""Retain readable geometry for the wheel/contact and stow checks at any mechanism pose."""
import json
from pathlib import Path
import unreal

root=Path(unreal.Paths.project_dir()).resolve()
evidence=root/'Automation/Evidence/Robot324-r3'
expected=json.loads((evidence/'moving-before.json').read_text('utf8'))
assets=(root/'Config/RobotMovingSupport.txt').read_text('utf8').splitlines()
assert set(assets)==set(expected)
changed=[]
for name in assets:
    relative=Path(name).relative_to('Content/Wayfarer/Meshes')
    assert len(relative.parts)==1 and relative.suffix=='.uasset'
    mesh=unreal.EditorAssetLibrary.load_asset('/Game/Wayfarer/Meshes/'+relative.stem)
    if not isinstance(mesh,unreal.StaticMesh):raise RuntimeError(name)
    if not mesh.get_editor_property('allow_cpu_access'):
        mesh.set_editor_property('allow_cpu_access',True)
        if not unreal.EditorAssetLibrary.save_loaded_asset(mesh,False):raise RuntimeError(name)
        changed.append(name)
    assert mesh.get_editor_property('allow_cpu_access')
(evidence/'moving-native.json').write_text(json.dumps(dict(checked=len(assets),changed=changed)),encoding='utf8')
