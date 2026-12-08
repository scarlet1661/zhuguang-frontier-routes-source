"""Identify K01's deployed load plate and try a recessed three-panel tread inside its stock envelope."""
import sys
import numpy as np
from PIL import Image,ImageDraw
from yard643 import L,Path,read,ref,write,flight_audit,probe

out=L/'Automation/Evidence/LiftPlate678'
source=L/'SourceData/import-manifest.json'
normal=out.parent/'Foreground665/normal/static.json'
seed=out.parent/'Crew368/shipping/720/crew368-state-107.json'
observer=Path(__file__).with_suffix('.inl')
mesh=out/'plate.json'


def shape():
    plate=next(p for p in read(source)['parts'] if p['id']=='part_00494')
    lo,hi=np.array([plate[k] for k in ('boundsMin','boundsMax')])-plate['origin']
    assert np.allclose(hi,[95,82,1],atol=.002) and np.allclose(lo,-hi,atol=.002)
    quads=[]
    def rectangle(x,y,z):
        return np.array([[-x,-y,z],[x,-y,z],[x,y,z],[-x,y,z]])
    def connect(a,b,slot):
        for i in range(4):
            j=(i+1)%4
            quads.append((np.array([a[i],a[j],b[j],b[i]]),slot))
    # Three connected cells, same exterior perimeter. Split long sides so the
    # adjacent inset cells share an edge instead of intersecting each other.
    bounds=[-82,-28,28,82]
    for i,(start,end) in enumerate(zip(bounds,bounds[1:])):
        centre=(start+end)/2
        half=(end-start)/2
        def section(x,y,z):
            return rectangle(x,y,z)+[0,centre,0]
        a=section(95,half,-1);b=section(95,half,1)
        quads.append((a[::-1],0))
        for k in [1,3]+([0] if i==0 else [])+([2] if i==2 else []):
            j=(k+1)%4;quads.append((np.array([a[k],a[j],b[j],b[k]]),0))
        c=section(81,half-5,1);d=section(79,half-7,.45)
        connect(b,c,0);connect(c,d,1);quads.append((d,2))
    # Exact oriented paired edges on this closed slab.
    from collections import Counter
    edges=Counter()
    faces=[]
    for points,slot in quads:
        for ids in ([0,1,2],[0,2,3]):
            tri=points[ids].tolist()
            edges.update((tuple(tri[k]),tuple(tri[(k+1)%3])) for k in range(3))
            faces.append(dict(points=tri,slot=slot))
    assert all(n==1 and edges[b,a]==1 for (a,b),n in edges.items())
    out.mkdir(exist_ok=True)
    write(mesh,dict(source=plate,faces=faces))


def identity():
    return {k:ref(v) for k,v in dict(inputs=mesh,observer=observer,seed=seed,base=normal,tool=Path(__file__)).items()}


def edit(name,raw):
    if name=='WayfarerPackageAudit.cpp':
        return b'#include "ProceduralMeshComponent.h"\n'+raw
    assert name=='WayfarerConsole603Audit.inl'
    def vector(pt):
        return 'FVector('+','.join(str(v) for v in pt)+')'
    faces=read(mesh)['faces']
    calls='\n'.join('Tri('+','.join(vector(pt) for pt in f['points'])+');' for f in faces if f['slot']==0)
    for slot in (1,2):
        calls+='\nFlush(); ++Slot;\n'+'\n'.join('Tri('+','.join(vector(pt) for pt in f['points'])+');' for f in faces if f['slot']==slot)
    return observer.read_text('utf8').replace('/* SHAPE */',calls).encode()


def validate(d):
    assert d['passed'] and not any(d[k] for k in ('osInput','personalSaveAccessed','nativeWindow'))
    m=d['presentationMetrics']; assert m['restored'] and m['passed']
    shots=m['samples']
    assert [s['file'] for s in shots]==['stock.png','deck-hidden.png','reinforced.png']
    for s in shots[1:]:
        for k in ('eye','rot','fov','exposure','floorTop','liftTop','deckLocation','collision'):
            assert s[k]==shots[0][k],k


if __name__=='__main__':
    action=sys.argv[1]
    if action=='build':
        shape();write(out/'inputs.json',identity())
        flight_audit.OUT=out/'build'
        flight_audit.OUT.mkdir(exist_ok=True)
        flight_audit.build(prepare=identity,audit=L/probe.SOURCE/'Private/WayfarerPatch323Audit.inl',
            edit_names={'WayfarerConsole603Audit.inl','WayfarerPackageAudit.cpp'},edit_source=edit,marker='K01 lift678 load plate')
    elif action=='capture':
        probe.capture(out,normal,identity,validate,'MAIN678',seed=seed,height=int(sys.argv[2]))
