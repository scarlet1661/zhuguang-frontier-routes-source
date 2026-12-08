"""A bounded, isolated reflection comparison using the accepted MAIN603 cook."""
import os,shutil,sys,tempfile,uuid
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];E=L/'Automation/Evidence/Cabin606'
sys.path.insert(0,str(L/'Tools/Surface577'))
from diagnose import read,write,sha,ref,module
P=Path(__file__).with_name('observer.inl');SOURCE=Path('Plugins/WayfarerRuntime/Source/WayfarerRuntime')
EXE=Path('WayfarerCandidate/Binaries/Win64/WayfarerCandidate-Win64-Shipping.exe')
STATIC=L/'Automation/Evidence/Console603/normal/static.json'
SEED=L/'Automation/Evidence/Relay435/native/20261110-190919-990478/online-at-hub.json'
NAMES=['left-baseline','left-world-shadows-off','left-cabin-shadows-off']

def identity():
    s=read(STATIC);assert s['passed'] and s['version']==603 and not s['testOnly']
    return dict(task='MAIN606',testOnly=True,installed=False,base=ref(STATIC),observer=ref(P),driver=ref(Path(__file__)),seed=ref(SEED),lightingSource=ref(L/SOURCE/'Private/WayfarerLighting.cpp'),config=ref(L/'Config/DefaultGame.ini'),captureBudget720=3,scope='Same seated left view: baseline, world light shadows off, cabin light shadows off. CastShadows only; no material, light intensity, exposure, geometry, collision or gameplay changes. Diagnostic variants are never installable.',personalSaveAccessed=False)

def prepare():
    E.mkdir(parents=True,exist_ok=True)
    sys.path.insert(0,str(L/'Tools'));from Workflow import plan,shared_markdown as md
    q=plan.create([str(p.relative_to(L)) for p in (Path(__file__),P)],task='MAIN606',test_only=True,impacts=['audit','visual'],surfaces=1,scope_review=identity()['scope'])
    write(E/'scope-plan.json',q);write(E/'inputs.json',identity())
    block="""## MAIN606 · 当前驾驶舱三角明暗来源隔离（Codex，2026-11-17）

MAIN605已排除两件接收面法线导入错误，MAIN604作者候选尚未出现。只用现装MAIN603 cook及独立测试EXE，同一坐姿左看720三张：原样、仅站内局部灯关闭投影、仅船内局部灯关闭投影。只改运行时CastShadows并恢复，不调亮度/曝光/材质，不重新试MAIN205阴影参数。关闭投影只是定位方法，不安装或发布为修复。

Tools/Cabin606，证据Cabin606；复用独立合成档、普通权限和RenderOffScreen，无OS窗口/输入/端点/UAC，不访问个人档。正式源码/资产/桌面603、Unity与冻结包保持。结论须等当前图和终态回执，只有编译成功不称验收完成。Claude继续MAIN604原主备，暂无新派工。

"""
    for path in (L/'Docs/ArtRequests.md',L.parent/'Starship-Interior/docs/并行开发.md'):
        md.insert_before(path,'## MAIN605 ·',block,identity='## MAIN606 ·')


def edit(name,raw):
    if name=='WayfarerConsole603Audit.inl':return P.read_bytes()
    assert name=='WayfarerPackageAudit.cpp'
    return b'#include "Components/PointLightComponent.h"\n#include "Components/SpotLightComponent.h"\n'+raw

def build():
    assert read(E/'inputs.json')==identity()
    B=E/'build';B.mkdir(exist_ok=True);assert not (B/'build.json').exists()
    sys.path.insert(0,str(L/'Tools/Patrol334'));import flight_audit as b
    b.OUT=B;b.build(prepare=identity,audit=L/SOURCE/'Private/WayfarerPatch323Audit.inl',edit_names={'WayfarerConsole603Audit.inl','WayfarerPackageAudit.cpp'},edit_source=edit,marker='cabin606 current wall shadow isolation')

def check(p):
    m=p['presentationMetrics'];assert p['passed'] and m['passed'] and m['testOnly'] and m['cabin606'] and m['restored'] and m['normalEntry'] and m['seated'] and m['assetsUnchanged']
    assert not p['personalSaveAccessed'] and not p['nativeWindow'] and not p['osInput']
    assert [x['file'] for x in m['samples']]==[n+'.png' for n in NAMES]
    assert m['samples'][0]['disabledShadowLights']==0
    for x in m['samples'][1:]:
        assert x['disabledShadowLights']>0
        for k in ('camera','rotation','fov','exposure','state'):assert x[k]==m['samples'][0][k],k


def capture(evidence=E, static=STATIC, make_identity=identity, validate=check, task='MAIN606', *, bundle=None, seed=SEED, height=720):
    assert read(evidence/'inputs.json')==make_identity()
    b=read(evidence/'build/build.json');binary=evidence/'build'/EXE.name
    assert b['testOnly'] and b['hostRestored'] and not b['installed'] and sha(binary)==b['sha']
    sys.path.insert(0,str(L/'Tools'));from Session370.capture import sources,campaign_flags
    assert {k.removeprefix('WayfarerRuntime/'):v for k,v in b['productionSources'].items()}==sources()
    assert height in (720,1080)
    r=evidence/str(height);assert not r.exists();r.mkdir()
    s=read(static);root=Path(s['root']);g=module('cabin606guard',L/'Tools/World279/native.py')
    assert not (L/'Automation/stop-shipping-acceptance').exists()
    state=dict(task=task,testOnly=True,installed=False,passed=False,height=height,sourceSHA=b['sha'],ordinaryAssetsSHA=sha(static),personalSaveAccessed=False,osInput=False,nativeWindows=0)
    with tempfile.TemporaryDirectory(prefix='Cabin606-test-',dir=L/'Builds') as temp:
        clone=Path(temp).resolve();assert clone.parent==(L/'Builds').resolve() and not clone.is_symlink()
        for name,h in s['hashes'].items():
            rel=Path(name);assert not rel.is_absolute() and '..' not in rel.parts and not {'saved','playerdata','userdata'}&{x.lower() for x in rel.parts}
            if len(rel.parts)==1:continue
            src=root/rel;dest=clone/rel;assert sha(src)==h;dest.parent.mkdir(parents=True,exist_ok=True)
            if rel==EXE:shutil.copy2(binary,dest)
            else:os.link(src,dest)
        if bundle:
            paks=clone/'WayfarerCandidate/Content/Paks'
            for ext in ('.utoc','.ucas','.pak'):
                name='Cavern613_P'+ext
                assert sha(bundle/name)==read(bundle/'files.json')[name] and not (paks/name).exists()
                shutil.copy2(bundle/name,paks/name)
        uid=uuid.uuid4().hex;fixture=clone/'WayfarerCandidate/Automation/Verification'/('save_package_'+uid)
        config=fixture/'UserData/Saved/Config/Windows';config.mkdir(parents=True)
        (config/'Engine.ini').write_bytes(b'[SystemSettings]\nt.MaxFPS=30\n');shutil.copy2(seed,fixture/'crew-seed.json')
        args=[str(clone/EXE),'-WayfarerPackageAudit','-WayfarerAuditId='+uid,'-WayfarerAuditPhase=108','-UserDir='+str(fixture/'UserData'),'-RenderOffScreen','-unattended','-nosplash','-nosound','-NoAudio','-NoLoadingScreen','-NoCrashDialog','-NoEpicPortal','-notraceserver','-windowed','-ForceRes',f'-ResX={height*16//9}',f'-ResY={height}',*campaign_flags(603)]
        write(r/'status.json',state);original_processes=g.guard.processes
        def observed_processes():
            assert not (L/'Automation/stop-shipping-acceptance').exists(),'Stop requested'
            return original_processes()
        g.guard.processes=observed_processes
        try:
            code=g.hidden(args,clone,dict(os.environ),'client',r)
            p=read(fixture/'phase-108.json');assert code==0;validate(p)
            state.update(passed=True,clientExited=True)
        finally:
            g.guard.processes=original_processes
            for f in fixture.iterdir():
                if f.is_file() and f.suffix in ('.png','.json'):shutil.copy2(f,r/f.name)
            write(r/'status.json',state);write(r/'originals.json',{f.name:sha(f) for f in r.glob('*.png')})
    assert state['passed'];print(task,'source isolation passed; direct visual review pending.')

if __name__=='__main__':
    if sys.argv[1]=='prepare':prepare()
    elif sys.argv[1]=='build':build()
    elif sys.argv[1]=='capture':capture()
    else:raise ValueError(sys.argv[1])
