"""Compare H08R3D and the furnished living deck in isolated Shipping. No desktop launch."""
from pathlib import Path
from statistics import median
from capture import camera, SURVEY, OUT, EVIDENCE, RELEASE, R34, FLIGHT, mount, digest, load, write, reserve, acceptance_session
import perf_ab as runner
import sys,os
import math
from build import CLIENT

names=['aft-800-look-aft','aft-850-starboard','hab-aft-look-fwd','hab-250-starboard','hold-entry-look-aft','pilot-workspace-clean']
final_pass=sys.argv[2].startswith('H08R3DHab14F') if __name__=='__main__' else False
walking=os.getenv('K01_MOVING_PERF')=='1'
stationary=__name__=='__main__' and sys.argv[-1]=='--stationary'
if stationary:
    sys.argv.pop()
    assert walking and final_pass
return_pair={'--compare-entry-return':('entry65','entry69'),'--compare-deck-reach':('entry69','deck70'),
             '--compare-cove':('entry69','cove75c'),'--compare-wall':('entry69','cove75d')}.get(sys.argv[-1])
compare_entry=__name__=='__main__' and return_pair is not None
if compare_entry:
    sys.argv.pop()
    assert walking and CLIENT.name in ('client1060','client1074','client1076','client1077','client1081','client1084','client1086') and os.getenv('K01_DIFFUSE_RETURN')==return_pair[1]
compare_optic=os.getenv('K01_OPTIC_AB')=='1'
if final_pass:
    names=['hab-aft-look-fwd','hab-250-starboard','hab-250-port']
camera.JOINTS.update({k:(v['eye'],v['aim'],v['fov']) for k,v in load(SURVEY/'cameras.json')['frames'].items()})
one=camera.frames(names)
def shots():
    if walking:
        return walking_views()
    return [dict(one[0],name='warm-up')]+[dict(v,name=f"{v['name']}.{i}") for i in range(2) for v in one]

def walking_views():
    route=load(OUT.parents[3]/'交付包/Antigravity-逐光美术/K01-INTERIOR-TRAVEL-PROOF/walk-camera-views.json')
    points={v['name']:v for v in route['views']}
    if stationary:
        # A zero-length path keeps the same client-side camera and GPU counters as the moving test.
        fixed=[dict(v,endEye=v['eye'],endAim=v['target']) for v in
               (points[k] for k in ('wp01_airlock_turn','wp05_bunk_bedside','wp07_galley_aft'))]
        return [dict(fixed[0],name='warm-up')]+fixed
    views=[]
    for start,finish in [('wp01_airlock_turn','wp03_mess_table'),('wp05_bunk_bedside','wp07_galley_aft'),
                         ('wp07_galley_aft','wp05_bunk_bedside')]:
        eye,aim=points[finish]['eye'],points[finish]['target']
        views.append(dict(points[start],name=start+'-to-'+finish,endEye=eye,endAim=aim))
    return [dict(points['wp01_airlock_turn'],name='warm-up')]+views
def attach(path,value):
    global locked,root
    if path.name=='helm-views.json':
        root=path.parents[4]
        assert root.parent==runner.OUT and root.name.startswith('client-')
        locked={runner.EXE:probe['sha256'], FLIGHT:digest(R34/'shipping-flightdeck.json')}
        locked.update({runner.PAKS+k:v['sha256'] for k,v in load(R34/'cooked.json')['patch'].items()})
        for key in zones:
            optics=None
            if compare_optic and variant=='stable':optics='E'
            if compare_entry and key==sys.argv[2]:
                optics=return_pair[0] if variant=='stable' else return_pair[1]
            locked.update(mount(root,key,load(root/FLIGHT)['anchorOrigin'],optics))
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
    runner.OUT=OUT/(('walk56-' if walking else 'perf-')+'-'.join(sys.argv[1:]))
    if walking and CLIENT.name in ('client1060','client1074','client1076','client1077','client1081','client1084','client1086'):
        # The Shipping EXE sits several levels under this stem; CreateProcessW still
        # rejects long application paths on this machine. Preserve full IDs in the manifest.
        import hashlib
        trial=dict(zones=sys.argv[1:],client=load(CLIENT/'build.json')['sha256'],
                   bounce=os.getenv('K01_DIFFUSE_RETURN','E'))
        if stationary:trial['camera']='stationary'
        if compare_entry:
            assert not compare_optic
            trial['baseline']=sys.argv[2]
            trial['baselineBounce']=return_pair[0]
        if compare_optic:
            candidate = sys.argv[2].removesuffix('67B').removesuffix('66A').removesuffix('65A')
            assert candidate.endswith('64B')
            trial['baseline']=candidate[:-3]
        ident=hashlib.sha256(repr(sorted(trial.items())).encode()).hexdigest()[:16]
        runner.OUT=OUT/('walk60-'+ident)
        runner.OUT.mkdir(exist_ok=True)
        write(runner.OUT/'selection.json',trial)
    runner.OUT.mkdir(exist_ok=True)
    assert len(sys.argv)==4 and sys.argv[2].startswith('H08R3DHab14')
    stable=OUT/'client1035d'
    results=[]
    installed=load(RELEASE/'installed.json')
    def desktop():
        return {k:digest(Path(installed['target'])/k) for k in installed['hashes'] if k in [runner.EXE,FLIGHT] or 'K01HelmNative_999_P.' in k}
    before=desktop()
    assert len(before)==5 and all(installed['hashes'][k]==v for k,v in before.items())
    with acceptance_session(),reserve('cook',timeout=360):
        sequence=['stable','zones'] if final_pass and not walking else ['stable','zones','zones','stable']
        for i,variant in enumerate(sequence):
            zones=sys.argv[1:] if variant=='zones' else ['M02R2','H08R3DHab14F' if sys.argv[2].startswith('H08R3DHab14F18') else 'H08R3D','C02']
            src=stable
            if os.getenv('K01_LIGHTLAB')=='1':
                assert sys.argv[2].startswith('H08R3DHab14F18K19')
                if variant=='zones':src=CLIENT
                else:zones=['M02R2','H08R3DHab14F18K','C02']
            if (compare_optic or compare_entry) and variant=='stable':
                zones=['M02R2',trial['baseline'],'C02']
            probe=load(src/'build.json')
            if walking:
                src=CLIENT
                assert src.name in ('client1056','client1060','client1074','client1076','client1077','client1081','client1084','client1086')
                if src.name in ('client1060','client1074','client1076','client1077','client1081','client1084','client1086'):
                    assert os.getenv('K01_DIFFUSE_RETURN','E') in ('C','D','E','F','wall64','wall64b','entry65','entry69','deck70','cove75','cove75b','cove75c','cove75d','cove82a','cove82b','cove82c','cove82d','cove82e','cove82f','cove82g')
                probe=load(src/'build.json')
            assert probe['r22ReferenceExeSHA256']==before[runner.EXE]
            probe['exe']=str(src/probe['binary'])
            count=240 if walking else 90
            _,rows=runner.launch(R34,1080,runner.OUT/'launch.log',probe,count,['r.VSync=0'])
            results.append(dict(variant=variant,proven=locked,raw=rows))
            write(runner.OUT/'runs.json',results)
            if walking:
                for view in shots()[1:]:
                    row,=rows[view['name']]
                    distance=math.dist(view['eye'],view['endEye'])
                    if stationary:
                        assert row['eyeMoves']==0 and row['eyeTravelCm']<.01,row
                    else:
                        assert row['eyeMoves']>=count-2 and abs(row['eyeTravelCm']-distance)<1.,row
                    assert row['endpointErrorCm']<.1 and not row['pathBlocked'],row
            print(i,variant,flush=True)
    assert desktop()==before
    metrics=['wallFrameMsMedian','wallFrameMsP95','gpuMsMedian','drawCallsMedian','sampleFrames']
    if walking:
        names=[v['name'] for v in shots()[1:]]
        metrics+=['eyeTravelCm','wallFrameMsP99','framesOver60Hz','streamingTextureBytes','nonStreamingTextureBytes','gpuSamples']
    summary={k:{variant:{metric:round(median(r[metric] for run in results if run['variant']==variant for r in run['raw'][k]),3)
                         for metric in metrics} for variant in ['stable','zones']} for k in names}
    write(runner.OUT/'summary.json',summary)
    print(summary)
