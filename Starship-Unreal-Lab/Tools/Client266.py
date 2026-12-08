"""Fixed CPU-verified Shipping candidate. Never launches a client or publishes it."""
from pathlib import Path
import ctypes, hashlib, json, os, shutil, subprocess, sys

LAB=Path(__file__).resolve().parents[1]; E=LAB/'Automation/Evidence'
OUT=E/'Client266-20261031'
CPU=E/'Presentation265-20261031/runtime-20261031-153519-4b28254a'
HOST=Path(os.environ['TEMP'])/'WayfarerPackaging/20261031-001700-ca683258'
SOURCE=Path('Plugins/WayfarerRuntime/Source')
CS='Plugins/WayfarerRuntime/Source/WayfarerRuntime/WayfarerRuntime.Build.cs'
POINTERS=('runtime-package-plan.json','runtime-package-verification.json','player-package-verification.json')
def read(p):return json.loads(p.read_text('utf-8-sig'))
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def write(p,v):
    p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def sources(root):return {p.relative_to(root).as_posix():sha(p) for p in (root/SOURCE).rglob('*') if p.is_file()}
def plain_tree(p):
    assert p.is_absolute() and p.resolve()==p
    for x in (p,*p.parents):assert not x.is_symlink() and not x.is_junction(),x
    if p.is_dir():
        for x in p.rglob('*'):assert not x.is_symlink() and not x.is_junction(),x
def idle_host():
    assert HOST.parent==Path(os.environ['TEMP'])/'WayfarerPackaging'
    plain_tree(HOST)
    q=subprocess.run(['powershell','-NoProfile','-NonInteractive','-Command',
        "$p='"+str(HOST).replace("'","''")+"'; @((Get-CimInstance Win32_Process -ErrorAction Stop) | Where-Object {($_.CommandLine -and $_.CommandLine.IndexOf($p,[StringComparison]::OrdinalIgnoreCase) -ge 0) -or ($_.ExecutablePath -and $_.ExecutablePath.StartsWith($p,[StringComparison]::OrdinalIgnoreCase))}).Count"],
        capture_output=True,text=True,creationflags=subprocess.CREATE_NO_WINDOW,check=True)
    # The observer's own command line contains the path. Ignore only its one
    # powershell.exe process, not any other host consumer.
    assert q.stdout.strip()=='1',('Host occupied',q.stdout)
def cpu_check():
    assert not ctypes.windll.shell32.IsUserAnAdmin()
    r=read(CPU/'status.json');v=read(E/'Presentation265-20261031/review.json')
    assert r['task']=='MAIN265' and r['passed'] and r['productionUnchanged'] and r['pid'] is None
    assert v['passed'] and len(v['currentRunReports'])==21 and v['screenComparisons']==1675
    for item in v['currentRunReports']:
        p=LAB/item['path'];assert sha(p)==item['sha256'] and read(p)['passed']
    for rel,h in read(CPU/'production-after.json').items():assert sha(LAB/rel)==h,rel
    compiled=Path(r['host'])
    assert sha(compiled/'Plugins/WayfarerRuntime/Binaries/Win64/UnrealEditor-WayfarerRuntime.dll')==read(CPU/'module-identity.json')['sha256']
    for rel,h in sources(LAB).items():
        if rel==CS:
            # Only the isolated editor commandlets needed extra editor modules.
            # Shipping gets the original production Build.cs, not their sources.
            a=(LAB/rel).read_text('utf-8-sig');b=(compiled/rel).read_text('utf-8-sig')
            assert a.replace('if (Target.bBuildEditor) PrivateDependencyModuleNames.Add("UnrealEd");','if (Target.bBuildEditor) PrivateDependencyModuleNames.AddRange(new[]{"UnrealEd","AssetTools","TargetPlatform"});')==b
        else:assert sha(compiled/rel)==h,rel
    return compiled
def check(plan=None):
    cpu_check();plan=plan or read(E/POINTERS[0])
    assert plan['task']=='MAIN266-client-package' and plan['packageRevision']=='main266-r1'
    assert plan['testOnly'] and not plan['desktopEligible'] and plan['configuration']=='Shipping'
    assert Path(plan['host'])==HOST and LAB/plan['buildStatus']==CPU/'build-status.json'
    assert sources(HOST)==sources(LAB)==plan['sourceHashes'],'Unexpected or changed Shipping source'
    assert read(HOST/'client266-marker.json')['task']=='MAIN266'
    assert sha(HOST/'Config/DefaultGame.ini')==plan['flightConfigSha256']
    for rel,h in plan['flightAssets'].items():assert sha(HOST/rel)==sha(LAB/rel)==h
    for rel,h in read(HOST/'package-source-manifest.json').items():assert sha(HOST/rel)==sha(LAB/rel)==h,rel
    assert not (HOST/'Content/Robot239').exists()
    return plan
def prepare():
    compiled=cpu_check();idle_host();assert not (OUT/'preparation.json').exists(),'Already prepared; reuse, never duplicate'
    plan=read(E/POINTERS[0]);prior=read(E/POINTERS[1])
    assert plan['task']=='MAIN259-desktop-package' and plan['packageRevision']=='main259-r3' and Path(plan['host'])==HOST
    assert prior['passed'] and prior['candidate']==read(E/'Desktop259-20261031/status.json')['candidate']
    for rel,h in prior['fileHashes'].items():assert sha(Path(prior['candidate'])/rel)==h
    for rel,h in read(HOST/'package-source-manifest.json').items():assert sha(HOST/rel)==sha(LAB/rel)==h,rel
    backup=OUT/'before';backup.mkdir(parents=True)
    for name in POINTERS:shutil.copy2(E/name,backup/name)
    for name in ('uat-started.json','UATLogs/Log.txt','package-source-manifest.json','WayfarerCandidate.uproject'):
        src=HOST/name
        if src.exists():dst=backup/name;dst.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(src,dst)
    shutil.copytree(HOST/'Config',backup/'Config')
    shutil.copytree(HOST/'Plugins/WayfarerRuntime/Binaries',backup/'Binaries')
    old=HOST/SOURCE;destination=(backup/'Source').absolute()
    plain_tree(old);plain_tree(destination.parent)
    assert old.parent==HOST/'Plugins/WayfarerRuntime' and destination.parent==backup.absolute() and not destination.exists()
    old.rename(destination)
    shutil.copytree(LAB/SOURCE,old)
    shutil.copytree(compiled/'Plugins/WayfarerRuntime/Binaries',HOST/'Plugins/WayfarerRuntime/Binaries',dirs_exist_ok=True)
    plan.update(task='MAIN266-client-package',packageRevision='main266-r1',buildStatus=(CPU/'build-status.json').relative_to(LAB).as_posix(),
        sourceHashes=sources(LAB),testOnly=True,desktopEligible=False,gpuReleasePending=True,
        releaseScope='CPU-verified MAIN265 source, official assets; no robot/rules3/camera-candidate activation')
    write(HOST/'client266-marker.json',dict(task='MAIN266',cpu=str(CPU)))
    write(E/POINTERS[0],plan);write(OUT/'plan.json',plan)
    marker=HOST/'uat-started.json';assert marker.parent==HOST and sha(marker)==sha(backup/'uat-started.json');marker.unlink()
    check(plan)
    write(OUT/'preparation.json',dict(task='MAIN266',host=str(HOST),cpuRun=str(CPU),sourceHashes=plan['sourceHashes'],
        previousCandidate=prior['candidate'],desktopChanged=False,personalSaveAccessed=False,authorAssetsChanged=False,
        editorOnlyBuildCsAdjustmentVerified=True,diagnosticSourcesExcluded=True))
    print('MAIN266 fixed host prepared; existing desktop and assets unchanged')
def finish():
    plan=check();p=read(E/POINTERS[1]);s=read(E/POINTERS[2])
    assert p['passed'] and p['testOnly'] and not p['desktopEligible'] and p['isolatedTask']==plan['task']
    assert Path(p['candidate']).name=='Unreal-Candidate-'+HOST.name+'-main266-r1' and s['passed'] and s['candidate']==p['candidate']
    for rel,h in p['fileHashes'].items():assert sha(Path(p['candidate'])/rel)==h
    for name in POINTERS:shutil.copy2(E/name,OUT/name)
    write(OUT/'status.json',dict(task='MAIN266',state='packaged-awaiting-gpu',cpuVerified=True,staticPackageVerified=True,
        candidate=p['candidate'],executable=s['executable'],executableSha256=sha(Path(s['executable'])),
        gpuVerified=False,installed=False,desktopChanged=False,personalSaveAccessed=False,testOnly=True,desktopEligible=False,
        pending=['Shipping 1080p/720p repair/device screens, failure/retry and player takeover','Actual docking and return cargo flow on MAIN264 source','MAIN263 orbit candidate remains off; explicit isolated activation and dedicated visual acceptance still required'],
        limitations=['PE asInvoker and disabled network plugins are static evidence only; no client launched in this step.']))
    restore()
    print('MAIN266 candidate retained; original package pointers restored; no client launched')
def activate(scope,resolution=None):
    """Select only this immutable candidate for a later low-GPU gated run."""
    import importlib.util
    spec=importlib.util.spec_from_file_location('shipping266',LAB/'Tools/Verify-ShippingRuntime.py')
    verifier=importlib.util.module_from_spec(spec);spec.loader.exec_module(verifier)
    assert not verifier.player_activity(verifier.processes()),'Player active; no client or selection change'
    assert scope in ('fixed-shipping-0-9','fixed-shipping-crew-21-23','fixed-shipping-repair-26-27','fixed-shipping-flight-visual-28-29')
    if scope in ('fixed-shipping-repair-26-27','fixed-shipping-flight-visual-28-29'):assert resolution in ([1920,1080],[1280,720])
    check(read(OUT/'plan.json'))
    receipt=read(OUT/'runtime-package-verification.json');static=read(OUT/'player-package-verification.json')
    assert receipt['passed'] and receipt['testOnly'] and not receipt['desktopEligible'] and static['passed']
    for rel,h in receipt['fileHashes'].items():assert sha(Path(receipt['candidate'])/rel)==h
    approval_path=LAB/'Automation/shipping-acceptance-authorization.json'
    previous=read(approval_path);assert previous.get('consumed') or not previous.get('evidence'),'Acceptance in progress'
    backup=OUT/'before/shipping-acceptance-authorization.json'
    if not backup.exists():shutil.copy2(approval_path,backup)
    for name in POINTERS:shutil.copy2(OUT/name,E/name)
    approval=dict(task='MAIN266',scope=scope,executableSha256=sha(Path(static['executable'])),consumed=False,
        lowGpuGate=True,noUAC=True,noOSInput=True,personalSaveAccessed=False,
        verifierSha256=sha(LAB/'Tools/Verify-ShippingRuntime.py'),resolution=resolution)
    write(approval_path,approval)
    print('Selected MAIN266 candidate; client not launched. Verify-ShippingRuntime still enforces its GPU and player gates.')
def restore():
    assert read(OUT/'plan.json')['task']=='MAIN266-client-package'
    active=read(E/POINTERS[0]);assert active['task'] in ('MAIN266-client-package','MAIN259-desktop-package')
    for name in POINTERS:
        shutil.copy2(OUT/'before'/name,E/name);assert sha(E/name)==sha(OUT/'before'/name)
    saved=OUT/'before/shipping-acceptance-authorization.json'
    if saved.exists():
        active=LAB/'Automation/shipping-acceptance-authorization.json';a=read(active)
        assert a.get('consumed') or not a.get('evidence'),'Acceptance in progress'
        shutil.copy2(saved,active)
    write(OUT/'pointers-restored.json',dict(task='MAIN266',restored=True,desktopCandidate=read(E/POINTERS[1])['candidate']))
if __name__=='__main__':
    calls={'flow':('fixed-shipping-0-9',None),'crew':('fixed-shipping-crew-21-23',None),
        'repair1080':('fixed-shipping-repair-26-27',[1920,1080]),'repair720':('fixed-shipping-repair-26-27',[1280,720]),
        'flight1080':('fixed-shipping-flight-visual-28-29',[1920,1080]),'flight720':('fixed-shipping-flight-visual-28-29',[1280,720])}
    assert len(sys.argv)==2
    if sys.argv[1] in calls:activate(*calls[sys.argv[1]])
    else:
        assert sys.argv[1] in ('prepare','check','finish','restore')
        globals()[sys.argv[1]]()
