"""Compare only the three caster flags identified by Cabin633, with MAIN712's released data and code."""
import sys
from pathlib import Path

lab=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(lab/'Tools/RockStation613'))
if __name__=='__main__' and sys.argv[1:]==['build']:
    sys.path.insert(0,str(lab/'Tools/UI298'))
    import release
from candidate_review import game, observe_stop_request
ev=lab/'Automation/Evidence'
out=ev/'Cabin633/current712'
observer=Path(__file__).with_suffix('.inl')


def build():
    from beacon_distance671 import build as compile_client
    from Build516 import benchmark
    from Workflow.resource_budget import reserve
    baseline=game.read(ev/'BenchLight712/normal/static.json')['sourceHashes']
    current=benchmark.release.playable.candidate.hashes(lab)
    archive=ev/'Berth711/bench-light/release-baseline'
    overrides={k:archive/k for k in baseline if current[k]!=baseline[k]}
    assert all(game.digest(p)==baseline[k] for k,p in overrides.items())
    key='WayfarerRuntime/Private/WayfarerConsole603Audit.inl'
    overrides[key]=observer
    out.mkdir(parents=True,exist_ok=True)
    game.guard.guard.require_no_authorization(game.guard.guard.processes(),out/'authorization.json',0)
    with reserve('build'):
        compile_client(out,712,isolated_sources=overrides)
    receipt=game.read(out/'build.json')
    assert receipt['hostRestored'] and receipt['sourceHashes']=={**baseline,key:game.digest(observer)}
    receipt.update(ordinarySources=False,testOnly=True,desktopEligible=False)
    game.write(out/'build.json',receipt)


def measure():
    import re
    import numpy as np
    from PIL import Image
    f=out/'720'
    run=game.read(f/'phase-108.json')
    assert run['passed'] and run['presentationMetrics']['restored']
    before,after=run['presentationMetrics']['samples']
    prior=game.read(ev/'Cabin633/720/phase-108.json')['presentationMetrics']['samples'][0]
    for k in ('camera','rotation'):
        def coordinates(frame):
            return [float(n) for n in re.findall(r'=([-\d.]+)',frame[k])]
        for sample in (before,after):
            assert len(coordinates(sample))==3 and np.allclose(coordinates(sample),coordinates(prior),rtol=0,atol=.001),k
    for k in ('fov','exposure'):
        assert before[k]==after[k] and before[k]==prior[k],k
    assert before['state']==after['state'] and before['state']['flight']['dock']=='outer_hub'
    assert any(r['casts'] for r in before['parts'])
    for a,b in zip(before['parts'],after['parts'],strict=True):
        assert a.keys()==b.keys() and all(a[k]==b[k] for k in a if k!='casts') and not b['casts']
    pts=game.read(ev/'Cabin632/boundary.json')['views']['720']['readings']
    readings={}
    luminance={}
    for s in (before,after):
        path=f/s['file']
        assert game.digest(path)==game.read(f/'captures.json')['images'][s['file']]
        arr=np.asarray(Image.open(path).convert('RGB'))@[.2126,.7152,.0722]
        assert arr.shape==(720,1280)
        values=[float(np.median(arr[y-1:y+2,x-1:x+2])) for x,y in (r['pixel'] for r in pts)]
        luminance[path.name]=[round(v,2) for v in values]
        readings[path.name]=[round(a-b,2) for a,b in zip(values[::2],values[1::2])]
    game.write(out/'measurements.json',dict(version=712,sameCameraAndExposure=True,parts=before['parts'],
        samples=[r['pixel'] for r in pts],luminance=luminance,brightMinusDark=readings,images=game.read(f/'captures.json')['images']))
    print(readings)


if __name__=='__main__':
    observe_stop_request()
    if sys.argv[1]=='build':
        build()
    elif sys.argv[1]=='measure':
        measure()
    elif sys.argv[1]=='capture':
        r=game.read(out/'build.json')
        binary=out/r['binary']
        assert r['testOnly'] and game.digest(binary)==r['sha256']
        game.capture('Console603',binary=binary,folder=out/'720',base_version=712,base_content_only=True,height=720)
        measure()
