"""Compare R34 observation-only vs compartment package in isolated Shipping. No desktop launch."""
from pathlib import Path
from statistics import median
from capture import camera, SURVEY, OUT, EVIDENCE, RELEASE, R34, FLIGHT, mount, digest, load, write, reserve, acceptance_session
import perf_ab as runner
import sys

names=['aft-800-look-aft','aft-850-starboard','hab-aft-look-fwd','hab-250-starboard','hold-entry-look-aft','pilot-workspace-clean']
camera.JOINTS.update({k:(v['eye'],v['aim'],v['fov']) for k,v in load(SURVEY/'cameras.json')['frames'].items()})
one=camera.frames(names)
def shots():
    return [dict(one[0],name='warm-up')]+[dict(v,name=f"{v['name']}.{i}") for i in range(2) for v in one]
def attach(path,value):
    global locked,root
    if path.name=='helm-views.json':
        root=path.parents[4]
        assert root.parent==runner.OUT and root.name.startswith('client-')
        locked={runner.EXE:probe['sha256'], FLIGHT:digest(R34/'shipping-flightdeck.json')}
        locked.update({runner.PAKS+k:v['sha256'] for k,v in load(R34/'cooked.json')['patch'].items()})
        for key in zones:
            locked.update(mount(root,key,load(root/FLIGHT)['anchorOrigin']))
        assert locked=={k:digest(root/k) for k in locked}
    write(path,value)
def validated(path):
    data=load(path)
    if path.name=='phase-108.json':
        actual={p['id']:p['mountedModules'] for p in data['presentationMetrics'].get('interiorPacks',[]) if p['mounted'] and not p['missingAssets']}
        assert actual=={z:load(OUT/z/'cooked.json')['modules'] for z in zones}
        assert locked=={k:digest(root/k) for k in locked}
    return data
if __name__=='__main__':
    assert runner.guard.normal_token(runner.guard.kernel.GetCurrentProcess()) and not runner.STOP.exists()
    runner.NORMAL=RELEASE
    runner.views,runner.write,runner.load=shots,attach,validated
    runner.OUT=OUT/('perf-'+'-'.join(sys.argv[1:]))
    runner.OUT.mkdir(exist_ok=True)
    stable=EVIDENCE/'K01HelmIntegration/perf-client-stable'
    results=[]
    installed=load(RELEASE/'installed.json')
    def desktop():
        return {k:digest(Path(installed['target'])/k) for k in installed['hashes'] if k in [runner.EXE,FLIGHT] or 'K01HelmNative_999_P.' in k}
    before=desktop()
    assert len(before)==5 and all(installed['hashes'][k]==v for k,v in before.items())
    with acceptance_session(),reserve('cook',timeout=360):
        for i,variant in enumerate(['stable','zones','zones','stable']):
            zones=sys.argv[1:] if variant=='zones' else []
            src=OUT/'client' if zones else stable
            probe=load(src/'build.json')
            assert probe['r22ReferenceExeSHA256']==before[runner.EXE]
            probe['exe']=str(src/probe['binary'])
            _,rows=runner.launch(R34,1080,runner.OUT/'launch.log',probe,90,['r.VSync=0'])
            results.append(dict(variant=variant,proven=locked,raw=rows))
            write(runner.OUT/'runs.json',results)
            print(i,variant,flush=True)
    assert desktop()==before
    summary={k:{variant:{metric:round(median(r[metric] for run in results if run['variant']==variant for r in run['raw'][k]),3)
                         for metric in ['wallFrameMsMedian','wallFrameMsP95','gpuMsMedian','drawCallsMedian','sampleFrames']}
                for variant in ['stable','zones']} for k in names}
    write(runner.OUT/'summary.json',summary)
    print(summary)
