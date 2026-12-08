"""Retain collision-support render buffers in the isolated candidate only."""
from pathlib import Path
import json, os, traceback
import unreal as U

ROOT=Path(U.Paths.project_dir()).resolve()
assert os.environ.get('WAYFARER_ROBOT245_FIXED')=='MAIN245'
assert ROOT==Path(os.environ['TEMP'])/'WayfarerPackaging/20261029-164902-511a2708'
assert json.loads((ROOT/'robot245-marker.json').read_text('utf-8'))['task']=='MAIN245'
R=dict(task='MAIN245',passed=False,assets=[],selected=0,productionModified=False)
EA=U.EditorAssetLibrary
try:
    level=U.get_editor_subsystem(U.LevelEditorSubsystem)
    assert level.load_level('/Game/Wayfarer/Maps/WayfarerPlay')
    selected={}
    for a in U.get_editor_subsystem(U.EditorActorSubsystem).get_all_level_actors():
        if a.get_editor_property('hidden'): continue
        for c in a.get_components_by_class(U.StaticMeshComponent):
            m=c.static_mesh
            if not m or not c.is_visible():continue
            center,extent,_=U.SystemLibrary.get_component_bounds(c)
            if all(v+e>=lo and v-e<=hi for v,e,lo,hi in zip(
                (center.x,center.y,center.z),(extent.x,extent.y,extent.z),(-1000,-240,-5),(700,240,185))):
                selected[m.get_path_name()]=m
    # These dynamically spawned cabin/cargo parts are not present in the map
    # before play. Keeping their buffers does not alter geometry or collision.
    for folder in ('Cabin','Cargo','FreightArt132'):
        for path in EA.list_assets('/Game/Wayfarer/Runtime/'+folder,recursive=True,include_folder=False):
            m=EA.load_asset(path)
            if isinstance(m,U.StaticMesh):selected[m.get_path_name()]=m
    R['selected']=len(selected)
    for path,m in sorted(selected.items()):
        before=m.get_editor_property('allow_cpu_access')
        if not before:
            assert path.startswith('/Game/'), 'Never modify engine assets: '+path
            m.set_editor_property('allow_cpu_access',True)
            assert EA.save_loaded_asset(m,False),path
        assert m.get_editor_property('allow_cpu_access')
        R['assets'].append(dict(path=path,changed=not before))
    assert R['selected']>100
    R['passed']=True
except BaseException:
    R['error']=traceback.format_exc()
finally:
    (ROOT/'robot245-cook-result.json').write_text(json.dumps(R,indent=2),encoding='utf-8')
if not R['passed']:raise RuntimeError(R['error'])
