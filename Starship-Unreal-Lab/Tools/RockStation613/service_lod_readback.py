"""Read the actual three render sections in a byte-identical isolated copy of the station module."""
import hashlib
import json
import os
from pathlib import Path
import unreal as u

lab=Path(os.environ['WF_CAVERN613_LAB'])
host=lab/'Automation/Work/Release382Assets'
assert host==Path(u.Paths.project_dir()).resolve() and '-nullrhi' in u.SystemLibrary.get_command_line().lower()
out=lab/'Automation/Evidence/CutFace616/service-lod'
source=json.loads((out/'ownership.json').read_bytes())
p=Path(source['installedMesh'])
content=p.relative_to(lab/'Content')
assert hashlib.sha256((host/'Content'/content).read_bytes()).hexdigest()==source['meshSHA']
mesh=u.load_asset('/Game/'+content.with_suffix('').as_posix())
lods=[]
for lod in range(mesh.get_num_lods()):
    sections=[]
    for section in range(mesh.get_num_sections(lod)):
        v,i,_,_,_=u.ProceduralMeshLibrary.get_section_from_static_mesh(mesh,lod,section)
        pts=[(round(p.x,3),round(p.y,3),round(p.z,3)) for p in v]
        sections.append(dict(section=section,triangles=len(i)//3,
            geometry=hashlib.sha256(json.dumps([pts,list(i)]).encode()).hexdigest()))
    lods.append(dict(lod=lod,sections=sections,triangles=sum(r['triangles'] for r in sections)))
(out/'native-lods.json').write_text(json.dumps(dict(meshSHA=source['meshSHA'],lods=lods),indent=2),'utf8')
