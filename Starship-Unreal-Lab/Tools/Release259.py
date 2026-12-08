"""Fixed MAIN259 desktop candidate gates; no player-data access or process launch."""
from pathlib import Path
import ast, ctypes, hashlib, json, shutil, struct, sys

LAB = Path(__file__).resolve().parents[1]
E = LAB / 'Automation/Evidence'
OUT = E / 'Desktop259-20261031'
CPU = E / 'FlightPilot256-20261030/runtime-20261031-124845-9e7cfe0c'
BASE_RUN = E / 'ShippingAcceptance/20261031-002502-27f62cf3'
PARTIAL_UI = E / 'ShippingAcceptance/20261031-123429-d3e13a28'
COMPLETE_UI = E / 'ShippingAcceptance/20261031-124229-f328cc78'
FAILED_CREW = E / 'ShippingAcceptance/20261031-124533-10477679'

def audit_only_fix():
    """r3 changes only the caption lookup in the fixed synthetic phase21."""
    saved=OUT/'source-before-crew-audit-fix'
    rel='Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/WayfarerPlayer213.inl'
    old=(saved/'WayfarerPlayer213.inl').read_bytes()
    before='HUD->ClickAuditButton(TEXT("授权泵芯 · 每次故障最多120 CR"))'.encode('utf-8')
    after=b'HUD->ClickAuditButton(TEXT("crew:parts"))'
    assert old.count(before)==1 and (LAB/rel).read_bytes()==old.replace(before,after)
    baseline=read(saved/'source-hashes.json');now=source_map(LAB)
    assert {k for k in set(baseline)|set(now) if baseline.get(k)!=now.get(k)}=={rel}
    r=read(FAILED_CREW/'status.json');detail=read(FAILED_CREW/'phase-21.json')
    assert not r['passed'] and r['pid'] is None and r['phase']==21 and r['phases'][0]['exitCode']==0
    assert not any(r['phases'][0][k] for k in ('elevated','nativeWindows','networkEndpoints','consentProcesses'))
    assert [c['name'] for c in detail['checks'] if not c['pass']]==[
        'actual Slate grants bounded parts permission','withhold parts uses normal crew command','fixed real player acceptance']
    return baseline
def read(p):
    b=p.read_bytes()
    return json.loads(b.decode('utf-16' if b[:2] in (b'\xff\xfe',b'\xfe\xff') else 'utf-8-sig'))
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def write(p,v):p.write_text(json.dumps(v,ensure_ascii=False,indent=2),encoding='utf-8')
def source_map(root):
    return {p.relative_to(root).as_posix():sha(p) for p in (root/'Plugins/WayfarerRuntime/Source').rglob('*') if p.is_file()}

def cpu_check():
    assert not ctypes.windll.shell32.IsUserAnAdmin()
    r=read(CPU/'status.json')
    assert r['task']=='MAIN256' and r['passed'] and r['productionUnchanged'] and r['pid'] is None
    for name in ('client-integration','engineer-runtime','interface231','repair230','flight233','flight-space235','flight-visual237','flight-path255','flight-pilot256','encounter242','encounter252'):
        assert read(CPU/(name+'-verification.json'))['passed'],name
    compiled=Path(read(CPU/'build-status.json')['package'])
    assert sha(compiled/'Plugins/WayfarerRuntime/Binaries/Win64/UnrealEditor-WayfarerRuntime.dll')==read(CPU/'module-identity.json')['sha256']
    assert source_map(LAB)==source_map(compiled),'Source changed since CPU verification'
    baseline=read(CPU/'production-before.json')
    for rel,h in baseline.items():
        if '/Source/' in rel:assert sha(LAB/rel)==h,rel
    assert 'bool SmoothFlightCandidate=false;' in (LAB/'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Public/WayfarerSession.h').read_text('utf-8-sig')
    return compiled

def prepare_plan(plan,host,receipt):
    assert receipt==CPU/'build-status.json'
    cpu_check()
    install=read(E/'FlightVisuals237-20261030/installed.json')
    visual=read(E/'FlightVisuals237-20261030/visual-review.json')
    assert install['installed'] and install['assetCount']==30 and visual['passed'] and visual['installed']
    assert source_map(host)==source_map(LAB)
    assets=install['assets']
    for rel,h in assets.items():assert sha(host/rel)==sha(LAB/rel)==h
    assert not (host/'Content/Robot239').exists()
    assert not any('Robot245' in p or 'Robot239.inl' in p for p in source_map(host))
    cfg=host/'Config/DefaultGame.ini'
    with cfg.open('a',encoding='utf-8') as f:
        f.write('\n+DirectoriesToAlwaysCook=(Path="/Game/Flight237")\n\n[WayfarerFlightVisuals]\nEnabled=True\nQuality=2\n')
    # The cook directory must belong to ProjectPackagingSettings, not Lighting.
    text=cfg.read_text('utf-8')
    text=text.replace('\n+DirectoriesToAlwaysCook=(Path="/Game/Flight237")\n','\n')
    anchor='+DirectoriesToAlwaysCook=(Path="/Game/Engineer216")'
    assert text.count(anchor)==1
    cfg.write_text(text.replace(anchor,anchor+'\n+DirectoriesToAlwaysCook=(Path="/Game/Flight237")'),encoding='utf-8')
    plan.update(task='MAIN259-desktop-package',testOnly=False,desktopEligible=True,
        flightAssets=assets,flightConfigSha256=sha(cfg),sourceHashes=source_map(host),
        releaseScope='Official installed assets; human crew and rules2 retained; no robot, rules3 or combat activation',
        gpuReleasePending=True)
    OUT.mkdir(exist_ok=True)
    write(OUT/'preparation.json',dict(task='MAIN259',host=str(host),cpuRun=str(CPU),
        sourceHashes=plan['sourceHashes'],assets=assets,personalSaveAccessed=False,
        previousTestOnlyPackagesUnchanged=True,desktopChanged=False))

def check(plan=None):
    cpu_check()
    plan=plan or read(E/'runtime-package-plan.json')
    assert plan['task']=='MAIN259-desktop-package' and not plan['testOnly'] and plan['desktopEligible']
    assert LAB/plan['buildStatus']==CPU/'build-status.json'
    host=Path(plan['host'])
    assert str(host)==read(OUT/'preparation.json')['host']
    assert source_map(host)==source_map(LAB)==plan['sourceHashes']
    assert sha(host/'Config/DefaultGame.ini')==plan['flightConfigSha256']
    for rel,h in plan['flightAssets'].items():assert sha(host/rel)==sha(LAB/rel)==h
    assert not (host/'Content/Robot239').exists()
    return plan

def prepare():
    cpu_check();OUT.mkdir(exist_ok=True)
    assert not (OUT/'preparation.json').exists(),'Reuse prepared host; do not duplicate'
    for name in ('runtime-package-plan.json','runtime-package-verification.json','player-package-verification.json'):
        shutil.copy2(E/name,OUT/('previous-'+name))
    shutil.copy2(LAB/'Automation/shipping-acceptance-authorization.json',OUT/'previous-authorization.json')
    import prepare_runtime_package
    prepare_runtime_package.prepare('Shipping',CPU/'build-status.json')
    check()

def retained_flow():
    """Keep real 0-4 evidence only when every non-UI runtime file is identical."""
    old=read(OUT/'source-before-ui-fix/runtime-package-plan.json')
    now=audit_only_fix()
    changed={k for k in set(now)|set(old['sourceHashes']) if now.get(k)!=old['sourceHashes'].get(k)}
    assert changed=={'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/'+n for n in ('WayfarerClientHUD.cpp','WayfarerPackageAudit.cpp')},changed
    proof=read(OUT/'ui-fix-scope.json')
    assert proof['sourceHashes']==now and proof['gameplayUnchanged']
    r=read(BASE_RUN/'status.json')
    assert r['executableSha256']=='528af2688d342461932b64020d4010f94b96ffc62a82fee93a892c9e4bd4bfd1' and r['pid'] is None
    assert r['phase']==5 and not r['passed']
    assert [p['phase'] for p in r['phases'][:5]]==list(range(5))
    assert all(p['passed'] and not any(p[k] for k in ('elevated','nativeWindows','networkEndpoints','consentProcesses')) for p in r['phases'][:5])
    assert read(BASE_RUN/'phase-4.json')['soakMetrics']['passed']
    seed=Path(r['fixture'])
    assert seed==LAB/'Builds/Unreal-Candidate-20261031-001700-ca683258/WayfarerCandidate/Automation/Verification/save_package_27f62cf320d84b8083a88de256210e55'
    assert sha(seed/'state-5.json')==sha(seed/'state-4.json')
    return BASE_RUN,r,seed

def retry_prepare():
    compiled=cpu_check()
    old=read(OUT/'source-before-ui-fix/runtime-package-plan.json');host=Path(old['host'])
    assert host==Path('C:/Users/A/AppData/Local/Temp/WayfarerPackaging/20261031-001700-ca683258')
    assert read(E/'PackageRuntime-20261031-001949-434-status.json')['exitCode']==0
    assert source_map(host)==old['sourceHashes']
    assert not (OUT/'ui-fix-scope.json').exists()
    delta=[k for k,h in source_map(LAB).items() if old['sourceHashes'].get(k)!=h]
    assert set(Path(k).name for k in delta)=={'WayfarerClientHUD.cpp','WayfarerPackageAudit.cpp'} and len(delta)==2
    write(OUT/'ui-fix-scope.json',dict(task='MAIN259-r2',sourceHashes=source_map(LAB),changed=delta,gameplayUnchanged=True,
        reason='Single-line market chip; stable info command and current trade-page audit; no simulation or save changes',
        retainedFlow=str(BASE_RUN),cpuRun=str(CPU)))
    retained_flow()
    backup=OUT/'build-r1';backup.mkdir()
    for name in ('uat-started.json','UATLogs','FinalLogs'):
        p=host/name
        if p.is_dir():shutil.copytree(p,backup/name)
        elif p.exists():shutil.copy2(p,backup/name)
    for k in delta:shutil.copy2(LAB/k,host/k)
    marker=host/'uat-started.json';assert marker.is_file() and sha(marker)==sha(backup/marker.name);marker.unlink()
    old.update(buildStatus=(CPU/'build-status.json').relative_to(LAB).as_posix(),sourceHashes=source_map(LAB),packageRevision='main259-r2')
    write(E/'runtime-package-plan.json',old);check(old)
    print('MAIN259 r2 same host prepared; immutable r1 candidate and evidence retained')

def retained_ui():
    """Only phases 5/6 completed before an external GPU workload interrupted 7."""
    r=read(PARTIAL_UI/'status.json')
    assert r['state']=='failed' and not r['passed'] and r['pid'] is None and r['phase']==7
    assert r['error']=='External GPU load returned for 15s; stop only owned test, do not accept contaminated run'
    old=read(OUT/'source-before-crew-audit-fix/player-package-verification.json')
    assert r['executableSha256']==sha(Path(old['executable']))
    assert [p['phase'] for p in r['phases']]==[5,6]
    assert all(p['passed'] and p['exitCode']==0 and not any(p[k] for k in ('elevated','nativeWindows','networkEndpoints','consentProcesses')) for p in r['phases'])
    for i in (5,6):assert read(PARTIAL_UI/f'phase-{i}.json')['passed']
    seed=Path(r['fixture'])
    assert seed==LAB/'Builds/Unreal-Candidate-20261031-001700-ca683258-main259-r2/WayfarerCandidate/Automation/Verification/save_package_d3e13a28c7de4e05b18e5d3a7f227c29'
    assert sha(seed/'state-4.json')==sha(seed/'state-5.json')==sha(seed/'state-6.json')
    return PARTIAL_UI,r,seed

def retained_presentation():
    baseline=audit_only_fix();retained_ui()
    r=read(COMPLETE_UI/'status.json')
    assert r['passed'] and r['state']=='completed' and r['pid'] is None
    assert [p['phase'] for p in r['phases']]==[7,8,9]
    old=read(OUT/'source-before-crew-audit-fix/runtime-package-plan.json')
    assert old['sourceHashes']==baseline
    assert r['executableSha256']==read(PARTIAL_UI/'status.json')['executableSha256']==read(FAILED_CREW/'status.json')['executableSha256']
    assert all(p['passed'] and p['exitCode']==0 and not any(p[k] for k in ('elevated','nativeWindows','networkEndpoints','consentProcesses')) for p in r['phases'])
    for i in (7,8,9):assert read(COMPLETE_UI/f'phase-{i}.json')['passed']
    return COMPLETE_UI,r

def crew_retry_prepare():
    cpu_check();baseline=audit_only_fix();retained_flow();retained_presentation()
    old=read(OUT/'source-before-crew-audit-fix/runtime-package-plan.json');host=Path(old['host'])
    assert host==Path('C:/Users/A/AppData/Local/Temp/WayfarerPackaging/20261031-001700-ca683258')
    assert source_map(host)==baseline and read(E/'PackageRuntime-20261031-004803-863-status.json')['exitCode']==0
    backup=OUT/'build-r2';backup.mkdir()
    for name in ('uat-started.json','UATLogs','FinalLogs'):
        p=host/name
        if p.is_dir():shutil.copytree(p,backup/name)
        elif p.exists():shutil.copy2(p,backup/name)
    rel='Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/WayfarerPlayer213.inl'
    shutil.copy2(LAB/rel,host/rel)
    marker=host/'uat-started.json';assert marker.is_file() and sha(marker)==sha(backup/marker.name);marker.unlink()
    old.update(buildStatus=(CPU/'build-status.json').relative_to(LAB).as_posix(),sourceHashes=source_map(LAB),packageRevision='main259-r3')
    write(OUT/'crew-audit-fix-scope.json',dict(task='MAIN259-r3',changed=[rel],sourceHashes=source_map(LAB),
        gameplayUnchanged=True,reason='Fixed synthetic phase21 uses stable crew:parts instead of obsolete caption',
        failedEvidence=str(FAILED_CREW),retainedPresentation=str(COMPLETE_UI),cpuRun=str(CPU)))
    write(E/'runtime-package-plan.json',old);check(old)
    print('MAIN259 r3 same host prepared; r2 candidate and original failure retained')

def authorize(scope,resolution):
    check()
    assert scope in ('fixed-shipping-0-9','fixed-shipping-presentation-5-9','fixed-shipping-presentation-7-9','fixed-shipping-flight-visual-28-29','fixed-shipping-crew-21-23','fixed-shipping-repair-26-27')
    if scope=='fixed-shipping-presentation-7-9':retained_ui()
    static=read(E/'player-package-verification.json');receipt=read(E/'runtime-package-verification.json')
    assert static['passed'] and receipt['passed'] and not receipt.get('testOnly')
    exe=Path(static['executable']);assert exe.is_relative_to(Path(receipt['candidate']))
    approval=dict(task='MAIN259',scope=scope,executableSha256=sha(exe),consumed=False,
        lowGpuGate=True,noUAC=True,noOSInput=True,personalSaveAccessed=False,
        verifierSha256=sha(LAB/'Tools/Verify-ShippingRuntime.py'),resolution=resolution)
    previous=read(LAB/'Automation/shipping-acceptance-authorization.json')
    assert previous.get('consumed') or not previous.get('evidence'),'An acceptance is in progress'
    write(LAB/'Automation/shipping-acceptance-authorization.json',approval)
    print(json.dumps(approval))

def runs_check():
    check()
    package=read(E/'runtime-package-verification.json')
    static=read(E/'player-package-verification.json')
    assert package['passed'] and static['passed'] and not package.get('testOnly')
    expected=sha(Path(static['executable']))
    for rel,h in package['fileHashes'].items():assert sha(Path(package['candidate'])/rel)==h
    found=[]
    for p in sorted((E/'ShippingAcceptance').glob('*/status.json')):
        r=read(p)
        if r.get('executableSha256')!=expected:continue
        if p.parent==PARTIAL_UI:
            retained_ui();continue
        assert r['passed'] and r['state']=='completed' and r['pid'] is None,('Unresolved current candidate run',str(p))
        assert all(x['passed'] and not any(x[k] for k in ('elevated','nativeWindows','networkEndpoints','consentProcesses')) for x in r['phases'])
        found.append((p.parent,r))
    def scoped(name):return [(p,r) for p,r in found if r['scope']==name]
    retained_flow()
    retained_ui()
    retained_presentation()
    flight=scoped('fixed-shipping-flight-visual-28-29')
    assert len(flight)==2 and {tuple(r['resolution']) for _,r in flight}=={(1920,1080),(1280,720)}
    assert all([p['phase'] for p in r['phases']]==[28,29] for _,r in flight)
    crew=scoped('fixed-shipping-crew-21-23');assert len(crew)==1 and [p['phase'] for p in crew[0][1]['phases']]==[21,23]
    for p,r in flight:
        assert read(E/('FlightVisuals237-20261030/pixels-'+p.name+'.json'))['luminancePassed']
    return package,static,found

def publish_prepare():
    package,static,runs=runs_check()
    visual=read(OUT/'visual-review.json')
    assert visual['task']=='MAIN259' and visual['passed'] and visual['executableSha256']==sha(Path(static['executable']))
    assert not (OUT/'launch-before.json').exists()
    old=E/'EngineerGait-20261028'
    tree=ast.parse((old/'install_shortcuts.py').read_text('utf-8'))
    fn=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='link')
    ns={'struct':struct};exec(compile(ast.Module(body=[fn],type_ignores=[]),'existing-link-parser','exec'),ns)
    rows=[]
    for i,p in enumerate((Path('C:/Users/A/Desktop/逐光：边境航线.lnk'),LAB/'启动逐光 Unreal 候选版.lnk'),1):
        d=ns['link'](p)
        assert not d['runAs'] and d['arguments']=='-NoEpicPortal -UserDir="C:\\Users\\A\\Documents\\ChatGPT\\游戏\\Starship-Unreal-Lab\\PlayerData\\Standalone"'
        shutil.copy2(p,OUT/f'shortcut-before-{i}.lnk');rows.append(dict(path=str(p),sha256=sha(p),**d))
    unity=Path('C:/Users/A/Desktop/逐光：边境航线（Unity 备用）.lnk')
    write(OUT/'launch-before.json',dict(links=rows,unityShortcut=str(unity),unityShortcutSha256=sha(unity)))
    for name in ('runtime-package-plan','runtime-package-verification','player-package-verification'):
        shutil.copy2(E/(name+'.json'),OUT/(name+'.json'))
    (OUT/'stage_shortcuts.ps1').write_text((old/'stage_shortcuts.ps1').read_text('utf-8').replace('MAIN215','MAIN259'),encoding='utf-8')
    installer=(old/'install_shortcuts.py').read_text('utf-8').replace('MAIN215','MAIN259')
    start=installer.index("run = read(Path(visual['run'])/'status.json')")
    end=installer.index('# Read-only process snapshot',start)
    installer=installer[:start]+"sys_path=PROJECT/'Tools'\nimport sys\nsys.path.insert(0,str(sys_path))\nfrom Release259 import runs_check\nruns_check()\nassert not package.get('testOnly')\n"+installer[end:]
    compile(installer,'MAIN259-shortcut-installer','exec')
    (OUT/'install_shortcuts.py').write_text(installer,encoding='utf-8')
    print('MAIN259 two shortcut proposals prepared; nothing launched')

def summary():
    package,static,runs=runs_check()
    rows=[]
    for p,r in runs:
        phases=[]
        for item in r['phases']:
            detail=read(p/('phase-'+str(item['phase'])+'.json'))
            phases.append(dict(phase=item['phase'],checks=len(detail.get('checks',[])),passed=detail['passed']))
        rows.append(dict(path=str(p),scope=r['scope'],resolution=r.get('resolution'),phases=phases))
    full,_,_=retained_flow()
    soak=read(full/'phase-4.json')['soakMetrics']
    data=dict(task='MAIN259',cpuRun=str(CPU),candidate=package['candidate'],
        executableSha256=sha(Path(static['executable'])),automatedChecksPassed=True,
        visualReviewPending=True,desktopChanged=False,personalSaveAccessed=False,
        runs=rows,retainedGameplayPhases=[0,1,2,3,4],retainedEvidence=str(full),retainedUI=[dict(run=str(PARTIAL_UI),phases=[5,6]),dict(run=str(COMPLETE_UI),phases=[7,8,9])],soak={k:soak[k] for k in ('passed','seconds','cycles','sessionReloads','failure')},
        limitations=['Automated actual Shipping viewport/Slate delegates; no human keyboard or mouse handling',
            'Existing human crew and rules2 retained; experimental robot/rules3/new star-system layers remain off',
            'Standard effect quality 2, specified resolutions and cameras only'])
    write(OUT/'acceptance-summary.json',data)
    print(json.dumps(data,ensure_ascii=False))

if __name__=='__main__':
    if sys.argv[1:] == ['prepare']:prepare()
    elif sys.argv[1:] == ['retry-prepare']:retry_prepare()
    elif sys.argv[1:] == ['crew-retry-prepare']:crew_retry_prepare()
    elif sys.argv[1:] == ['check']:check();print('MAIN259 gates passed')
    elif sys.argv[1:] == ['publish-prepare']:publish_prepare()
    elif sys.argv[1:] == ['summary']:summary()
    elif len(sys.argv)==4 and sys.argv[1]=='authorize':
        authorize(sys.argv[2],[1920,1080] if sys.argv[3]=='1080' else [1280,720])
    else:raise SystemExit('Fixed prepare/check/authorize only')
