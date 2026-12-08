"""A bounded, isolated reflection comparison using the accepted MAIN594 cook."""
import os,shutil,sys,tempfile,uuid
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];E=L/'Automation/Evidence/Lighting597'
sys.path.insert(0,str(L/'Tools/Surface577'))
from diagnose import read,write,sha,ref,module
P=Path(__file__).with_name('observer.inl');SOURCE=Path('Plugins/WayfarerRuntime/Source/WayfarerRuntime')
EXE=Path('WayfarerCandidate/Binaries/Win64/WayfarerCandidate-Win64-Shipping.exe')
STATIC=L/'Automation/Evidence/Workbay594/normal/static.json'
SEED=L/'Automation/Evidence/Relay435/native/20261110-190919-990478/online-at-hub.json'
NAMES=['service-baseline','service-full-specular','rear-baseline','rear-full-specular']

def identity():
    s=read(STATIC);assert s['passed'] and s['version']==594 and not s['testOnly']
    assert Path(s['root']).resolve()==(L/'Builds/Wayfarer-Playable-594/Windows').resolve()
    return dict(task='MAIN597',testOnly=True,installed=False,base=ref(STATIC),observer=ref(P),driver=ref(Path(__file__)),seed=ref(SEED),lightingSource=ref(L/SOURCE/'Private/WayfarerLighting.cpp'),config=ref(L/'Config/DefaultGame.ini'),variants=[.5,1],captureBudget720=4,scope='Only four K-01 task-light SpecularScale values. All lamp brightness, radius, color, position, shadows, exposure, materials, meshes, collision and session state unchanged; restore at exit. Existing accepted594 assets, no rejected P4 assets.',personalSaveAccessed=False)

def prepare():
    E.mkdir(parents=True,exist_ok=True)
    sys.path.insert(0,str(L/'Tools'));from Workflow import plan,shared_markdown as md
    q=plan.create([str(p.relative_to(L)) for p in (Path(__file__),P)],task='MAIN597',test_only=True,impacts=['audit'],surfaces=2,scope_review=identity()['scope'])
    write(E/'scope-plan.json',q);write(E/'inputs.json',identity())
    write(E/'progress.json',dict(task='MAIN597',status='diagnostic-prepared',desktop=594,goalComplete=False,next='One720 two-view comparison; only if clear gain prepare normal-client integration.'))
    block='''## MAIN597 · 红隼维修工作灯镜面分量诊断（Codex，2026-11-17）

MAIN596 P4已因正常视距收益不足拒装，本轮不重开模型。Claude MAIN595仍只有source-p0，继续原工具/手轮主备，无新派工。工程推进MAIN577光照/反射方向：DefaultGame的CabinSpecularScale为0.50，现装四盏Task工作灯实际按此削弱镜面分量；先用已验MAIN594成品资源做隔离临时0.5→1对照，判断新机柜的金属响应是否因该项减弱。与已停止的室外次方向光强度/玻璃反射试验不同，结论不预设。

仅light_part_01384/01558/01602/01646四灯SpecularScale；灯位、亮度、半径、颜色、阴影、曝光、其它灯、全部模型材质和会话保持。普通框架独立合成档、无窗口/OS输入/网络/授权；测试EXE只在副本运行，桌面和源码不改。720p两个正常工位前后共4图，有明确收益才准备正式接入和普通两档验收；无收益停止，不重复旧几何/航次/事务。证据Lighting597，测试图必须标为隔离诊断，不冒称已发布普通版本。

'''
    for path in (L/'Docs/ArtRequests.md',L.parent/'Starship-Interior/docs/并行开发.md'):
        md.insert_before(path,'## MAIN596 ·',block,identity='## MAIN597 ·')

def edit(name,raw):
    if name=='WayfarerWorkbay594Audit.inl':return P.read_bytes()
    assert name=='WayfarerPackageAudit.cpp'
    return b'#include "Components/PointLightComponent.h"\n#include "Components/SpotLightComponent.h"\n'+raw

def build():
    assert read(E/'inputs.json')==identity()
    B=E/'build';B.mkdir(exist_ok=True);assert not (B/'build.json').exists()
    sys.path.insert(0,str(L/'Tools/Patrol334'));import flight_audit as b
    b.OUT=B;b.build(prepare=identity,audit=L/SOURCE/'Private/WayfarerPatch323Audit.inl',edit_names={'WayfarerWorkbay594Audit.inl','WayfarerPackageAudit.cpp'},edit_source=edit,marker='lighting597 fixed task specular')

def check(p):
    m=p['presentationMetrics'];assert p['passed'] and m['passed'] and m['testOnly'] and m['lighting597'] and m['restored'] and m['normalEntry'] and m['assetsAndOtherLightsUnchanged']
    assert not p['personalSaveAccessed'] and not p['nativeWindow'] and not p['osInput']
    assert len(m['lamps'])==4 and all(x['baselineSpecular']==.5 for x in m['lamps'])
    assert [x['file'] for x in m['samples']]==[n+'.png' for n in NAMES]
    for i in (0,2):
        a,b=m['samples'][i:i+2];assert a['specular']==[.5]*4 and b['specular']==[1]*4
        for k in ('camera','rotation','fov','exposure','state'):assert a[k]==b[k],k

def capture():
    assert read(E/'inputs.json')==identity()
    b=read(E/'build/build.json');binary=E/'build'/EXE.name
    assert b['testOnly'] and b['hostRestored'] and not b['installed'] and sha(binary)==b['sha']
    sys.path.insert(0,str(L/'Tools'));from Session370.capture import sources,campaign_flags
    assert {k.removeprefix('WayfarerRuntime/'):v for k,v in b['productionSources'].items()}==sources()
    r=E/'720';assert not r.exists();r.mkdir()
    s=read(STATIC);root=Path(s['root']);g=module('lighting597guard',L/'Tools/World279/native.py')
    assert not (L/'Automation/stop-shipping-acceptance').exists()
    state=dict(task='MAIN597',testOnly=True,installed=False,passed=False,height=720,sourceSHA=b['sha'],ordinaryAssetsSHA=sha(STATIC),personalSaveAccessed=False,osInput=False,nativeWindows=0)
    with tempfile.TemporaryDirectory(prefix='Light597-test-',dir=L/'Builds') as temp:
        clone=Path(temp).resolve();assert clone.parent==(L/'Builds').resolve() and not clone.is_symlink()
        for name,h in s['hashes'].items():
            rel=Path(name);assert not rel.is_absolute() and '..' not in rel.parts and not {'saved','playerdata','userdata'}&{x.lower() for x in rel.parts}
            if len(rel.parts)==1:continue
            src=root/rel;dest=clone/rel;assert sha(src)==h;dest.parent.mkdir(parents=True,exist_ok=True)
            if rel==EXE:shutil.copy2(binary,dest)
            else:os.link(src,dest)
        uid=uuid.uuid4().hex;fixture=clone/'WayfarerCandidate/Automation/Verification'/('save_package_'+uid)
        config=fixture/'UserData/Saved/Config/Windows';config.mkdir(parents=True)
        (config/'Engine.ini').write_bytes(b'[SystemSettings]\nt.MaxFPS=30\n');shutil.copy2(SEED,fixture/'crew-seed.json')
        args=[str(clone/EXE),'-WayfarerPackageAudit','-WayfarerAuditId='+uid,'-WayfarerAuditPhase=108','-UserDir='+str(fixture/'UserData'),'-RenderOffScreen','-unattended','-nosplash','-nosound','-NoAudio','-NoLoadingScreen','-NoCrashDialog','-NoEpicPortal','-notraceserver','-windowed','-ForceRes','-ResX=1280','-ResY=720',*campaign_flags(594)]
        write(r/'status.json',state);original_processes=g.guard.processes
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
            write(r/'status.json',state);write(r/'originals.json',{f.name:sha(f) for f in r.glob('*.png')})
    assert state['passed'];print('Isolated597 comparison mechanically passed; direct visual review pending.')

if __name__=='__main__':
    if sys.argv[1]=='prepare':prepare()
    elif sys.argv[1]=='build':build()
    elif sys.argv[1]=='capture':capture()
    else:raise ValueError(sys.argv[1])
