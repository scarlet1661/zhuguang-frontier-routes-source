"""Check the five current optional-hardware pairs absent from the old author bake."""
import functools,importlib.util
import numpy as np
from prepare import L,E,P,read,sha,write
def module(name,p):
    s=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
raw=module('upgrade596_raw',P/'source/fbx_raw.py');raw.parse_fbx=functools.lru_cache(maxsize=4)(raw.parse_fbx)
geo=module('upgrade596_geo',P/'source/d03_geom.py')
C=read(E/'cpu.json');Z=np.load(E/'expected.npz')
items={p['id']:p for p in read(L/'SourceData/runtime-cabin-bindings.json')['items']}
pairs=[('part_00270','kpart_02055'),('part_01457','kpart_02030'),('part_01459','kpart_02052'),('part_01476','kpart_02049'),('part_01520','kpart_02120')]
rows=[];inputs={}
def vt(tr):
    v,i=np.unique(tr.reshape(-1,3),axis=0,return_inverse=True);return v,i.reshape(-1,3)
for pid,kid in pairs:
    p=C['parts'][pid];k=items[kid];f=L/'SourceData/RuntimeCabin/FBX'/k['fbx'];inputs[str(f)]=sha(f)
    m=raw.model_mesh(f,kid);v=np.array(m['vertices'])*[100,-100,100]+k['origin']
    t=np.array([[a[0],a[j],a[j+1]] for a in m['polygons'] for j in range(1,len(a)-1)])
    before=geo.relation(*vt(Z[pid+'_old_p']+p['origin']),v,t)
    values=[]
    for lod in range(3):
        after=geo.relation(*vt(Z[pid+'_'+str(lod)+'_p']+p['origin']),v,t)
        assert geo.cls(before)==geo.cls(after),(pid,kid,lod,before,after)
        # Two different inherited embeddings: intersecting surfaces, or a whole
        # clamp contained in the insulation box. Neither has positive clearance.
        if pid=='part_01459':
            assert before['kind']==after['kind']=='embedded/intersecting'
            assert before['edgeCrossings']>0 and after['edgeCrossings']>0
        elif pid=='part_01476':
            assert before['partInsideNeighbourShare']==after['partInsideNeighbourShare']==1
        elif pid=='part_00270':
            assert abs(before['minDistCm']-1.5)<.001 and abs(after['minDistCm']-1.5)<.001
        else:
            assert before is None and after is None
        values.append(dict(lod=lod,relation=after))
    rows.append(dict(part=pid,hardware=kid,before=before,lods=values))
write(E/'upgrade-contacts.json',dict(passed=True,pairs=rows,sourceHashes=inputs,cabinBindingsSHA=sha(L/'SourceData/runtime-cabin-bindings.json'),
    note='Independent source/candidate check. Original clip embedding into insulation boxes retained; no gameplay or collision change.'))
print('Five optional-hardware pairs /3LODs retain original contact and clearance.')
