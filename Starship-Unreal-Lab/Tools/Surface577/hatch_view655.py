"""Render two ordinary berth orbits of the existing material pair; no asset cook."""
import sys
from hangar646 import L,probe,flight_audit,seed,ref,read,write,Path

out=L/'Automation/Evidence/Hatch655'
normal=out.parent/'Tank650/normal/static.json'
mesh=out.parent/'BerthPanels653/latches-mesh.json'
observer=Path(__file__).with_suffix('.inl')

def identity():
    return {k:ref(v) for k,v in dict(mesh=mesh,observer=observer,tool=Path(__file__),published=normal,seed=seed).items()}

def edit(name,raw):
    if name=='WayfarerPackageAudit.cpp':
        key=b'#include "WayfarerPackageAudit.h"'
        assert raw.count(key)==1
        return raw.replace(key,key+b'\n#include "ProceduralMeshComponent.h"')
    data=read(mesh)
    def vector(p,unit=1):return 'FVector('+','.join(format(float(x)*unit,'.8f') for x in p)+')'
    s=observer.read_text('utf8').replace('/* PIVOT */',vector(data['pivotShipCm']))
    s=s.replace('/* POINTS */',',\n'.join(vector(p,100) for p in data['points']))
    s=s.replace('/* FACES */',',\n'.join('{'+','.join(map(str,(*face,slot)))+'}' for face,slot in zip(data['faces'],data['slots'],strict=True)))
    return s.encode()

def validate(r):
    assert r['passed'] and not any(r[k] for k in ('personalSaveAccessed','osInput','nativeWindow')),r.get('presentationMetrics')
    samples=r['presentationMetrics']['samples']
    assert len(samples)==4
    for a,b in zip(samples[::2],samples[1::2]):
        assert not a['visible'] and b['visible'] and b['noCollision']
        assert all(a[k]==b[k] for k in ('eye','rot','source','exposure','fov'))

if __name__=='__main__':
    out.mkdir(exist_ok=True)
    assert not (L/'Automation/stop-shipping-acceptance').exists()
    if sys.argv[1]=='build':
        write(out/'inputs.json',identity())
        flight_audit.OUT=out/'build';flight_audit.OUT.mkdir(exist_ok=True)
        flight_audit.build(prepare=identity,audit=L/probe.SOURCE/'Private/WayfarerPatch323Audit.inl',
            edit_names={'WayfarerConsole603Audit.inl','WayfarerPackageAudit.cpp'},edit_source=edit,marker='hatch655 paired berth views')
    else:
        probe.capture(out,normal,identity,validate,'MAIN655',seed=seed,height=int(sys.argv[1]))
