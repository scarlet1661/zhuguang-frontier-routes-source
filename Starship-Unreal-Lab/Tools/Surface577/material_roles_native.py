"""One hidden NullRHI read, reusing the existing isolated host and material copies."""
import os
import sys
from pathlib import Path

sys.dont_write_bytecode=True
from diagnose import L,E,read,write,sha,ref,module

H=L/'Automation/Work/Release382Assets';O=E/'material-roles-native'
assert not O.exists(),'Retain prior attempt, inspect rather than rerun.'
g=module('roles577guard',L/'Tools/World279/native.py');g.idle(H)
manifest=read(L/'SourceData/import-manifest.json')
ids={'part_01821','part_01822','part_01823','part_01839','part_02516'}
meshes=[];copies=[];pins={}
for p in manifest['parts']:
    if p['id'] not in ids:continue
    rel='Content/Wayfarer/Meshes/'+Path(p['fbx']).stem+'_'+p['id']+'.uasset'
    assert (L/rel).is_file(),rel
    pins[rel]=sha(L/rel)
    if (H/rel).exists():assert sha(H/rel)==pins[rel],rel
    else:copies.append(rel)
    meshes.append(dict(asset='/Game/'+rel[8:-7],sourceId=p['id'],sourceSlots=p['slots']))
assert len(meshes)==5
O.mkdir()
write(O/'inputs.json',dict(task='MAIN577',meshes=meshes,meshPins=pins,script=ref(Path(__file__).with_name('read_material_roles.py'))))
made=[]
try:
    for rel in copies:
        p=H/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((L/rel).read_bytes());made.append(rel)
    args=[str(g.base.ENGINE/'Binaries/Win64/UnrealEditor-Cmd.exe'),str(H/'HostProject.uproject'),'-run=pythonscript',
          '-script='+str(Path(__file__).with_name('read_material_roles.py')),*g.FLAGS]
    env=dict(os.environ,WF577_LAB=str(L),WAYFARER_COMMANDLET='1',PYTHONDONTWRITEBYTECODE='1')
    sys.path.insert(0,str(L/'Tools/Workflow'))
    from resource_budget import reserve
    with reserve('texture',timeout=60):code=g.hidden(args,H,env,'read',O)
    assert code==0 and (O/'read.json').exists(),'Readback failed; retain log.'
    result=read(O/'read.json')
    for rel,h in result['sourceHashes'].items():assert sha(L/rel)==sha(H/rel)==h
finally:
    for rel in made:
        p=(H/rel).resolve();assert p.is_relative_to((H/'Content').resolve())
        assert sha(p)==sha(L/rel)==pins[rel];p.unlink()
    write(O/'protection.json',dict(productionUnchanged=all(sha(L/k)==h for k,h in pins.items()),hostCopiesRemoved=made,personalSaveAccessed=False))
print([(m['path'],m.get('scalars'),m['blend']) for m in result['materials']])
