"""Identify the contribution of the fill and the star separately in the current cook."""
import sys
from pathlib import Path
import numpy as np
from PIL import Image
import probe
from probe import L, read, write, sha, ref

E=L/'Automation/Evidence/Cabin633'
STATIC=L/'Automation/Evidence/Mouth624/normal/static.json'
observer=Path(__file__).with_suffix('.inl')

def identity():
    s=read(STATIC)
    installed=read(STATIC.parents[1]/'desktop-installation.json')
    assert s['version']==installed['version']==624 and s['passed'] and not s['testOnly']
    assert sha(Path(installed['executable']))==installed['executableSha256']
    return dict(task='MAIN633',static=ref(STATIC),seed=ref(probe.SEED),driver=ref(Path(__file__)),
                observer=ref(observer),captureDriver=ref(Path(probe.__file__)),testOnly=True)

def build():
    sys.path.insert(0,str(L/'Tools/Patrol334'))
    import flight_audit as builder
    sys.path.insert(0,str(L/'Tools'))
    from Workflow import plan
    E.mkdir(exist_ok=True)
    write(E/'scope-plan.json',plan.create([str(p.relative_to(L)) for p in (Path(__file__),Path(probe.__file__),observer)],
        task='MAIN633',test_only=True,impacts=['visual','audit'],surfaces=1,scope_review='Isolate directional lights on the left liner, same seat and 720p composition.'))
    write(E/'inputs.json',identity())
    builder.OUT=E/'build'
    builder.OUT.mkdir(exist_ok=True)
    def edit(name,raw):
        if name=='WayfarerConsole603Audit.inl':return observer.read_bytes()
        assert name=='WayfarerPackageAudit.cpp'
        return b'#include "Components/DirectionalLightComponent.h"\n'+raw
    builder.build(prepare=identity,audit=L/probe.SOURCE/'Private/WayfarerPatch323Audit.inl',
        edit_names={'WayfarerConsole603Audit.inl','WayfarerPackageAudit.cpp'},edit_source=edit,
        marker='cabin633 isolated directional contribution')

def validate(report):
    m=report['presentationMetrics']
    assert report['passed'] and not report['personalSaveAccessed'] and not report['nativeWindow'] and not report['osInput']
    assert all(m[k] for k in ('passed','normalEntry','restored','directional633','testOnly'))
    rows=m['samples']
    assert [(r['file'],r['fillVisible'],r['starVisible']) for r in rows]==[
        ('left-baseline.png',True,True),('left-fill-off.png',False,True),('left-star-off.png',True,False)]
    assert all(r[k]==rows[0][k] for r in rows for k in ('camera','rotation','fov','exposure','state','fillForward','starForward'))
    assert rows[0]['state']['flight']['dock']=='outer_hub'

def measure():
    directory=E/'720'
    report=read(directory/'phase-108.json')
    validate(report)
    assert read(directory/'status.json')['passed']
    baseline=read(E.parent/'Cabin632/boundary.json')['views']['720']
    result={}
    for row in report['presentationMetrics']['samples']:
        path=directory/row['file']
        image=Image.open(path).convert('RGB')
        assert image.size==(1280,720) and sha(path)==read(directory/'originals.json')[path.name]
        lum=np.asarray(image) @ [.2126,.7152,.0722]
        values=[]
        for r in baseline['readings']:
            x,y=r['pixel']
            values.append(round(float(np.median(lum[y-1:y+2,x-1:x+2])),2))
        result[path.name]=dict(image=ref(path),luma=values,
            pairedDifference=[round(a-b,2) for a,b in zip(values[::2],values[1::2])])
    write(E/'comparison.json',dict(terminal=ref(directory/'phase-108.json'),source=ref(E.parent/'Cabin632/boundary.json'),samples=result))
    print({k:v['pairedDifference'] for k,v in result.items()})

if __name__=='__main__':
    if sys.argv[1]=='build':build()
    elif sys.argv[1]=='capture':
        probe.capture(E,STATIC,identity,validate,'MAIN633')
        measure()
    else:raise ValueError(sys.argv[1])
