"""Build original-pixel boards and record the two service views of the actual sample."""
import hashlib
import importlib.util
import json
from pathlib import Path
import numpy as np
from PIL import Image

LAB = Path(__file__).resolve().parents[2]
OUT = LAB/'Automation/Evidence/PumpHandwheel739'
BASE = OUT.parent/'PumpCasing739r1'
spec = importlib.util.spec_from_file_location('mount_boards',LAB/'Tools/PumpMount739/compare.py')
boards = importlib.util.module_from_spec(spec)
spec.loader.exec_module(boards)


def read(path):
    return json.loads(path.read_bytes())


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def box(coords, height):
    return tuple(round(x*height/720) for x in coords)


def photos(height):
    folder=OUT/str(height)
    previous=BASE/str(height)
    obs=read(folder/'wheel-witness.json')
    side_before,side_after=obs['samples']
    assert all(side_before[k]==side_after[k] for k in ('eye','target','fov','rim','collisionOff'))
    assert side_before['collisionOff'] and not side_before['glandOnPipe'] and side_after['glandOnPipe']
    assert side_after['mesh'].endswith('SM_K01_C02_HandwheelB') and side_after['mount'].endswith('SM_K01_C02_ValveGlandB')
    assert abs(obs['isolatedTurnDegrees']-45)<.05
    now,old=[read(p/'captures.json') for p in (folder,previous)]
    assert now['clientSha256']==read(OUT/'observer/build.json')['sha256']
    now_service,old_service=[next(r for r in d['samples'] if r['file']=='pump-ready.png') for d in (now,old)]
    assert now_service==old_service
    assert digest(folder/'crew-seed.json')==digest(previous/'crew-seed.json')
    assert read(folder/'client-safety.json')['exitCode']==0
    result=read(folder/'phase-110.json')
    assert result['passed'] and result['actualPackagedClient'] and result['presentationMetrics']['normalEntry']
    assert not any(result[k] for k in ('osInput','personalSaveAccessed','nativeWindow'))
    seed,finished=read(folder/'crew-seed.json'),read(folder/'repaired.json')
    def installs(d):
        return [r for r in d['economy']['ledger'] if r.get('kind')=='pump_install']
    assert len(installs(finished))==len(installs(seed))+1
    assert installs(finished)==installs(read(previous/'repaired.json')) and finished['voyage']['resolved']
    report={}
    for name,p,q,roi in (
        ('service',previous/'pump-ready.png',folder/'pump-ready.png',(800,298,987,485)),
        ('angle',folder/'wheel-angle-before.png',folder/'wheel-angle-after.png',(430,187,820,557))):
        images=[Image.open(path).convert('RGB') for path in (p,q)]
        assert all(im.size==(height*16//9,height) for im in images)
        a,b=[np.asarray(im.crop(box(roi,height)),dtype=np.int16) for im in images]
        diff=np.max(np.abs(a-b),axis=2)
        report[name]=dict(before=p.relative_to(LAB).as_posix(),after=q.relative_to(LAB).as_posix(),
                          sha256=[digest(p),digest(q)],region=box(roi,height),pixelsOver16=int((diff>16).sum()))
        if (name,height) in (('service',720),('angle',1080)):
            if name=='angle':
                images=[im.crop(box(roi,height)) for im in images]
            boards.pair(images,['原手轮','B · 三辐铸轮'],OUT/(name+'-pair-'+str(height)+'.png'))
    return dict(ordinaryEntry=True,seedSha=digest(folder/'crew-seed.json'),stockRim=side_after['rim'],
                isolatedTurnDegrees=obs['isolatedTurnDegrees'],glandFixedToPipe=True,
                originalServiceCamera=now_service,angleCamera=side_after['eye'],angleTarget=side_after['target'],
                images=report,pumpInstallsAdded=1,coolingRestored=True)


if __name__=='__main__':
    native=read(OUT/'reopen.json')
    assert native==read(OUT/'import.json')
    report=dict(stage='isolated ordinary Shipping client, MAIN738 content with accepted C2 test assets',
                desktopInstallation=False,native=native,fit=read(OUT/'fit.json'),
                gitSourceTreeModifiedForRuntime=False,mounted=read(OUT/'combined/files.json'),
                runs={str(h):photos(h) for h in (720,1080)})
    (OUT/'review.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
