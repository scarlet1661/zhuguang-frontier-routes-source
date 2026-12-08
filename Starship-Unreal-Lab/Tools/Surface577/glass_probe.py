"""One isolated front-layer glass reflection comparison on r6 assets."""
import os,shutil,sys,tempfile,uuid
from pathlib import Path
sys.dont_write_bytecode=True
from diagnose import L,E,read,write,sha,ref,module
O=E/'glass-probe';P=Path(__file__).with_name('glass_observer.inl')
SOURCE=Path('Plugins/WayfarerRuntime/Source/WayfarerRuntime')
EXE=Path('WayfarerCandidate/Binaries/Win64/WayfarerCandidate-Win64-Shipping.exe')
STATIC=E/'normal-r6/static.json'
SEED=L/'Automation/Evidence/Crew368/shipping/720/crew368-state-107.json'
NAMES=['glass-oblique-before','glass-oblique-after','glass-seat-before','glass-seat-after']

def identity():
    s=read(STATIC)
    assert s['passed'] and s['version']==577 and not s['testOnly']
    assert Path(s['root']).resolve()==(L/'Builds/Wayfarer-Playable-577-r6/Windows').resolve()
    return dict(task='MAIN577 glass diagnosis',testOnly=True,base=ref(STATIC),probe=ref(P),
        driver=ref(Path(__file__)),seed=ref(SEED),mapRead=ref(E/'glass-lighting-native-r2/read.json'),
        variants=[0,1],scope='Only front-layer glass reflection CVar; restore original. Same two cameras, assets, lights and exposure.',
        captureBudget=4,personalSaveAccessed=False,installed=False)

def edit(name,raw):
    if name=='WayfarerSurface577Audit.inl':return P.read_bytes()
    assert name=='WayfarerPackageAudit.cpp'
    return b'#include "HAL/IConsoleManager.h"\n'+raw

def build():
    O.mkdir(parents=True,exist_ok=True);B=O/'build';B.mkdir(exist_ok=True)
    assert not (B/'build.json').exists()
    write(O/'inputs.json',identity())
    sys.path.insert(0,str(L/'Tools/Patrol334'));import flight_audit as b
    b.OUT=B
    b.build(prepare=identity,audit=L/SOURCE/'Private/WayfarerPatch323Audit.inl',
        edit_names={'WayfarerSurface577Audit.inl','WayfarerPackageAudit.cpp'},edit_source=edit,
        marker='glass577 supported reflection switches')

def check(p):
    m=p['presentationMetrics']
    assert p['passed'] and m['passed'] and m['testOnly'] and m['glassProbe'] and m['restored'] and m['sessionUnchanged']
    assert not p['personalSaveAccessed'] and not p['nativeWindow'] and not p['osInput']
    assert len(m['glassBindings'])==3
    assert [x['file'] for x in m['samples']]==[n+'.png' for n in NAMES]
    for a,b in (m['samples'][:2],m['samples'][2:]):
        assert a['frontLayerEnable']==0 and b['frontLayerEnable']==1
        assert a['frontLayerAllow']==b['frontLayerAllow']==1
        assert not a['postProcessFrontLayer']
        for k in ('camera','rotation','fov','exposure','state','external','seated'):
            assert a[k]==b[k], k
    assert m['samples'][0]['external'] and m['samples'][2]['seated'] and not m['samples'][2]['external']


def capture(height):
    assert height in (720,1080)
    assert read(O/'inputs.json')==identity()
    b=read(O/'build/build.json');binary=O/'build'/EXE.name
    assert b['testOnly'] and b['hostRestored'] and not b['installed'] and sha(binary)==b['sha']
    sys.path.insert(0,str(L/'Tools'));from Session370.capture import sources,campaign_flags
    assert {k.removeprefix('WayfarerRuntime/'):v for k,v in b['productionSources'].items()}==sources()
    r=O/str(height);assert not r.exists(),'Retain previous run; inspect before retry.';r.mkdir()
    s=read(STATIC);root=Path(s['root'])
    g=module('glass577guard',L/'Tools/World279/native.py')
    assert not (L/'Automation/stop-shipping-acceptance').exists()
    state=dict(task='MAIN577 glass diagnosis',testOnly=True,installed=False,passed=False,height=height,
        sourceSHA=b['sha'],ordinaryAssetsSHA=sha(STATIC),personalSaveAccessed=False,osInput=False,nativeWindows=0)
    with tempfile.TemporaryDirectory(prefix='Glass577-test-',dir=L/'Builds') as temp:
        clone=Path(temp).resolve();assert clone.parent==(L/'Builds').resolve() and not clone.is_symlink()
        for name,h in s['hashes'].items():
            rel=Path(name);assert not rel.is_absolute() and '..' not in rel.parts
            assert not {'saved','playerdata','userdata'}&{x.lower() for x in rel.parts}
            if len(rel.parts)==1:continue
            src=root/rel;dest=clone/rel;assert sha(src)==h;dest.parent.mkdir(parents=True,exist_ok=True)
            if rel==EXE:shutil.copy2(binary,dest)
            else:os.link(src,dest)
        uid=uuid.uuid4().hex;fixture=clone/'WayfarerCandidate/Automation/Verification'/('save_package_'+uid)
        config=fixture/'UserData/Saved/Config/Windows';config.mkdir(parents=True)
        (config/'Engine.ini').write_bytes(b'[SystemSettings]\nt.MaxFPS=30\n')
        shutil.copy2(SEED,fixture/'crew-seed.json')
        args=[str(clone/EXE),'-WayfarerPackageAudit','-WayfarerAuditId='+uid,'-WayfarerAuditPhase=108',
            '-UserDir='+str(fixture/'UserData'),'-RenderOffScreen','-unattended','-nosplash','-nosound','-NoAudio',
            '-NoLoadingScreen','-NoCrashDialog','-NoEpicPortal','-notraceserver','-windowed','-ForceRes',
            f'-ResX={height*16//9}',f'-ResY={height}',*campaign_flags(577)]
        write(r/'status.json',state)
        original_processes=g.guard.processes
        def observed_processes():
            assert not (L/'Automation/stop-shipping-acceptance').exists(),'Stop requested'
            return original_processes()
        g.guard.processes=observed_processes
        try:
            code=g.hidden(args,clone,dict(os.environ),'client',r)
            p=read(fixture/'phase-108.json');assert code==0;check(p)
            state.update(passed=True,clientExited=True)
        finally:
            g.guard.processes=original_processes
            for f in fixture.iterdir():
                if f.is_file() and f.suffix in ('.png','.json'):shutil.copy2(f,r/f.name)
            write(r/'status.json',state)
            write(r/'originals.json',{f.name:sha(f) for f in r.glob('*.png')})
    assert state['passed'];print('Isolated glass comparison passed mechanically; visual judgment pending')

if __name__=='__main__':
    if sys.argv[1]=='build':build()
    elif sys.argv[1]=='capture':capture(int(sys.argv[2]))
    else:raise ValueError(sys.argv[1])
