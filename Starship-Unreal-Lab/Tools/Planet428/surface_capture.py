"""Isolated planetary depth actual-client review; reusable process/GPU guards, no OS input."""
import ctypes,os,sys,shutil,subprocess,tempfile,time,uuid
from pathlib import Path
sys.dont_write_bytecode=True
LAB=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent;OUT=LAB/'Automation/Evidence/Planet428/surface-streaming-r1'
sys.path.insert(0,str(LAB/'Tools'))
from Session370.capture import read,write,sha,sources,SOURCE,EXE
from Outer425.capture import seed
from Exterior427.capture import baseline,gate as unused_gate
NAMES=['agri-far','agri-resident','agri-cap','agri-air','agri-ground','moon-cap','moon-ground']

def identity():
    e=OUT.parent;r=read(e/'surface-material/receipt.json');p=read(e/'horizon-current.json')
    assert r['passed'] and p['passed'] and p['hostRestored'] and p['sources']==sources()
    assert r['shaderSHA256']==sha(HERE/'Surface.hlsl')
    return dict(task='MAIN428',testOnly=True,fixtureSha256=sha(HERE/'surface_visual.inl'),
                driverSha256=sha(Path(__file__)),seedSha256=sha(seed()),nativeReceiptSha256=sha(e/'surface-material/receipt.json'))


def edit(name,raw):
    if name=='WayfarerTerminal372Audit.inl':return (HERE/'surface_visual.inl').read_bytes()
    assert name=='WayfarerPackageAudit.cpp'
    return b'#include "WayfarerPlanetTerrain.h"\n#include "WayfarerWorldReference.h"\n#include "Camera/PlayerCameraManager.h"\n#include "Engine/Texture2D.h"\n'+raw

def build():
    data=identity();sys.path.insert(0,str(LAB/'Tools/World278'));sys.path.insert(0,str(LAB/'Tools/Patrol334'))
    import flight_audit as builder
    from shipping import HOST
    builder.OUT=OUT/'shipping';builder.OUT.mkdir(exist_ok=True,parents=True)
    assert not (builder.OUT/'build.json').exists()
    plugin=Path('Plugins/WayfarerRuntime/WayfarerRuntime.uplugin');old=(HOST/plugin).read_bytes()
    write(OUT/'visual-inputs.json',data)
    try:
        # UBT needs the same declared ProceduralMesh module dependency as the candidate.
        (HOST/plugin).write_bytes((LAB/plugin).read_bytes())
        builder.build(prepare=identity,audit=LAB/SOURCE/'Private/WayfarerPatch323Audit.inl',
            edit_names={'WayfarerTerminal372Audit.inl','WayfarerPackageAudit.cpp'},edit_source=edit,marker='planet428 isolated visual fixture only')
    finally:(HOST/plugin).write_bytes(old)
    assert (HOST/plugin).read_bytes()==old
    r=read(builder.OUT/'build.json');r['pluginSha256']=sha(LAB/plugin);write(builder.OUT/'build.json',r)

def gate():
    sys.path.insert(0,str(LAB/'Tools/Playable273'));import verify as runner
    g=runner.guard;players=g.player_activity(g.processes());reader=g.GpuLoad()
    try:time.sleep(1);gpu=reader.sample()
    finally:reader.close()
    state=dict(players=players,gpu=gpu,stop=(LAB/'Automation/stop-shipping-acceptance').exists())
    state['eligibleForSustainedGate']=not players and not state['stop'] and gpu['externalBusyPercent']<=15
    write(OUT/'gpu-status.json',state);return runner,state

def capture(height):
    assert height in (720,1080);assert read(OUT/'visual-inputs.json')==identity()
    build=read(OUT/'shipping/build.json');binary=OUT/'shipping'/EXE.name
    assert build['testOnly'] and build['hostRestored'] and not build['installed'] and build['sha']==sha(binary)
    assert {k.removeprefix('WayfarerRuntime/'):v for k,v in build['productionSources'].items()}==sources()
    assert build['pluginSha256']==sha(LAB/'Plugins/WayfarerRuntime/WayfarerRuntime.uplugin')
    static=baseline();root=Path(static['root']);assets=read(OUT.parent/'surface-bundle/manifest.json')
    assert assets['testOnly'] and not assets['installed'] and assets['nativeReceiptSha256']==sha(OUT.parent/'surface-material/receipt.json')
    assert {Path(p).name for p in assets['files']}=={'Planet428.utoc','Planet428.ucas','Planet428.pak'}
    assert all(Path(p).parent==OUT.parent/'surface-bundle' and sha(Path(p))==h for p,h in assets['files'].items())
    result=OUT/'shipping'/str(height);assert not (result/'status.json').exists(),'Prior evidence retained; diagnose before retry'
    runner,first=gate()
    if not first['eligibleForSustainedGate']:return dict(deferred=True,reason='Game or external GPU busy; no client launched')
    result.mkdir(exist_ok=True);guard=runner.guard;assert guard.normal_token(guard.kernel.GetCurrentProcess())
    runner.gate.low_load(result)
    ident=uuid.uuid4().hex;state=dict(task='MAIN428',testOnly=True,passed=False,sha256=sha(binary),height=height,pid=None,
        installed=False,actualPackagedClient=True,nativeWindows=0,osInput=False,personalSaveAccessed=False,inputIdentitySha256=sha(OUT/'visual-inputs.json'))
    samples=[]
    with tempfile.TemporaryDirectory(prefix='Planet428-test-',dir=LAB/'Builds') as tmp:
        clone=Path(tmp).resolve();assert clone.parent==(LAB/'Builds').resolve() and not clone.is_symlink()
        for name,h in static['hashes'].items():
            rel=Path(name);assert not rel.is_absolute() and '..' not in rel.parts and not {'saved','playerdata','userdata'} & {n.lower() for n in rel.parts}
            if len(rel.parts)==1:continue
            a,b=root/rel,clone/rel;assert sha(a)==h;b.parent.mkdir(parents=True,exist_ok=True)
            if rel==EXE:shutil.copy2(binary,b)
            else:os.link(a,b)
        for p,h in assets['files'].items():shutil.copy2(p,clone/'WayfarerCandidate/Content/Paks'/Path(p).name)
        fixture=clone/'WayfarerCandidate/Automation/Verification'/('save_package_'+ident)
        config=fixture/'UserData/Saved/Config/Windows';config.mkdir(parents=True)
        (config/'Engine.ini').write_text('[SystemSettings]\nt.MaxFPS=30\n','utf8')
        shutil.copy2(seed(),fixture/'crew-seed.json')
        state['fixture']=str(fixture);proc=None;reader=guard.GpuLoad()
        try:
            args=[str(clone/EXE),'-WayfarerPackageAudit','-WayfarerAuditId='+ident,'-WayfarerAuditPhase=108','-UserDir='+str(fixture/'UserData'),
                '-RenderOffScreen','-unattended','-nosplash','-nosound','-NoAudio','-NoLoadingScreen','-NoCrashDialog','-NoEpicPortal','-notraceserver','-windowed','-ForceRes',f'-ResX={height*16//9}',f'-ResY={height}']
            with (result/'client.log').open('wb') as log:proc=subprocess.Popen(args,cwd=clone,creationflags=subprocess.CREATE_NO_WINDOW,stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT)
            state['pid']=proc.pid;write(result/'status.json',state);start=last=time.monotonic();busy=None
            while proc.poll() is None:
                assert not (LAB/'Automation/stop-shipping-acceptance').exists(),'Stop requested'
                assert guard.normal_token(guard.W.HANDLE(int(proc._handle))) and not guard.windows(proc.pid)
                snap=guard.processes();guard.require_no_authorization(snap,result/'authorization.json',proc.pid)
                assert not guard.player_activity(snap,proc.pid),'User game active'
                assert not guard.endpoints(proc.pid),'Unexpected network endpoint'
                now=time.monotonic()
                if now-last>=1:
                    value=reader.sample(proc.pid);samples.append(value);last=now
                    busy=(now if busy is None else busy) if value['externalBusyPercent']>40 else None
                    assert busy is None or now-busy<15,'External workload resumed'
                assert now-start<480,'Client timeout';time.sleep(.1)
            state['exitCode']=proc.returncode
            report=read(fixture/'phase-108.json');write(result/'phase-108.json',report)
            assert proc.returncode==0 and report['passed'],report.get('checks')
            assert report['actualPackagedClient'] and not report['nativeWindow'] and not report['personalSaveAccessed']
            assert [s['file'] for s in report['presentationMetrics']['samples']]==[n+'.png' for n in NAMES]
            state['passed']=True
        finally:
            if proc is not None and proc.poll() is None:proc.terminate();proc.wait(timeout=20)
            reader.close();state['pid']=None
            for p in fixture.iterdir():
                if p.is_file() and p.suffix in ('.png','.json'):shutil.copy2(p,result/p.name)
            for folder in ('Logs','Crashes'):
                p=fixture/'UserData/Saved'/folder
                if p.is_dir():shutil.copytree(p,result/folder,dirs_exist_ok=True)
            write(result/'gpu.json',samples);write(result/'originals.json',{p.name:sha(p) for p in result.glob('*.png')});write(result/'status.json',state)
    return state

if __name__=='__main__':
    ctypes.windll.kernel32.SetErrorMode(0x8003)
    if sys.argv[1]=='build':build()
    elif sys.argv[1]=='gate':print(gate()[1])
    else:print(capture(int(sys.argv[1])))
