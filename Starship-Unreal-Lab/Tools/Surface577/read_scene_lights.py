"""Read the current authored map lights in NullRHI; no save, Play or GPU."""
import hashlib,json,os
from pathlib import Path
import unreal as u
L=Path(os.environ['WF577_LAB']);H=Path(os.environ['WF577_LIGHT_HOST'])
O=L/'Automation/Evidence/Surface577/scene-lights-native'
assert Path(u.Paths.project_dir()).resolve()==H.resolve()
assert '-nullrhi' in u.SystemLibrary.get_command_line().lower()
assert not (O/'read.json').exists()
rel='Content/Wayfarer/Maps/WayfarerPlay.umap'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(L/rel)==sha(H/rel)
assert u.get_editor_subsystem(u.LevelEditorSubsystem).load_level('/Game/Wayfarer/Maps/WayfarerPlay')
rows=[]
for a in u.get_editor_subsystem(u.EditorActorSubsystem).get_all_level_actors():
    for c in a.get_components_by_class(u.DirectionalLightComponent):
        rot=c.get_world_rotation();col=c.get_editor_property('light_color')
        rows.append(dict(type='directional',actor=a.get_name(),path=c.get_path_name(),
            intensity=c.get_editor_property('intensity'),visible=c.is_visible(),
            rotation=[rot.pitch,rot.yaw,rot.roll],color=[col.r,col.g,col.b],
            priority=c.get_editor_property('forward_shading_priority'),
            atmosphereSun=c.get_editor_property('atmosphere_sun_light'),
            castShadows=c.get_editor_property('cast_shadows'),
            mobility=str(c.get_editor_property('mobility'))))
    for c in a.get_components_by_class(u.SkyLightComponent):
        cube=c.get_editor_property('cubemap')
        rows.append(dict(type='sky',actor=a.get_name(),path=c.get_path_name(),
            intensity=c.get_editor_property('intensity'),visible=c.is_visible(),
            source=str(c.get_editor_property('source_type')),
            cubemap=cube.get_path_name() if cube else None,
            realTime=c.get_editor_property('real_time_capture')))
assert rows
(O/'read.json').write_bytes((json.dumps(dict(task='MAIN577',readOnly=True,nativeExecuted=True,
    gpuVerified=False,playStarted=False,assetsSaved=False,mapSHA=sha(L/rel),lights=rows,
    scope='Authored scene components; runtime sun rotation inferred separately from current owning C++.'),indent=2)+'\n').encode())
