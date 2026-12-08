"""Read authored local reflection captures and sky source in the installed world map."""
import hashlib
import json
import os
from pathlib import Path

import unreal as u

lab = Path(os.environ['WF656_LAB'])
host = Path(os.environ['WF656_HOST'])
assert Path(u.Paths.project_dir()).resolve() == host.resolve()
assert '-nullrhi' in u.SystemLibrary.get_command_line().lower()
rel = Path('Content/Wayfarer/Maps/WayfarerPlay.umap')
sha = lambda f: hashlib.sha256(f.read_bytes()).hexdigest()
digest = sha(lab/rel)
assert digest == sha(host/rel)
assert u.get_editor_subsystem(u.LevelEditorSubsystem).load_level('/Game/Wayfarer/Maps/WayfarerPlay')
actors = u.get_editor_subsystem(u.EditorActorSubsystem).get_all_level_actors()
captures = []
skies = []
for actor in actors:
    for component in actor.get_components_by_class(u.ReflectionCaptureComponent):
        cube = component.get_editor_property('cubemap')
        captures.append(dict(name=component.get_path_name(),kind=component.get_class().get_name(),
                             source=str(component.get_editor_property('reflection_source_type')),
                             cubemap=cube.get_path_name() if cube else None))
    for component in actor.get_components_by_class(u.SkyLightComponent):
        cube = component.get_editor_property('cubemap')
        skies.append(dict(name=component.get_path_name(),source=str(component.get_editor_property('source_type')),
                          cubemap=cube.get_path_name() if cube else None))
assert skies and len(actors)>0 and digest==sha(lab/rel)==sha(host/rel)
dest = lab/'Automation/Evidence/Canopy656/map-read.json'
dest.write_bytes(json.dumps(dict(map=str(rel),mapSHA=digest,actorsInspected=len(actors),localCaptures=captures,
                                sky=skies,scope='Authored map only. Runtime-spawned components are outside this inventory.'),
                           indent=2).encode())
