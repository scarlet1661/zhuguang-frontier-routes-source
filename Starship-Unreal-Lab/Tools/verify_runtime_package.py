"""Verify actual cooked container contents before retaining a local candidate."""
import csv
import hashlib
import json
import re
import shutil
from pathlib import Path

LAB=Path(__file__).resolve().parents[1]
E=LAB/'Automation/Evidence'
read=lambda p:json.loads(p.read_text(encoding='utf-8-sig'))
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
plan=read(E/'runtime-package-plan.json')
host=Path(plan['host'])
receipts=[read(p) for p in E.glob('PackageRuntime-*-status.json')]
assert any(r.get('package')==str(host) and r.get('state')=='completed' and r.get('exitCode')==0 for r in receipts)
listing=max(E.glob('runtime-package-content-*.csv'),key=lambda p:p.stat().st_mtime)
with listing.open(encoding='utf-8-sig',newline='') as file:
    rows=list(csv.DictReader(file,skipinitialspace=True))
assert rows and all(r['ContainerName']=='WayfarerCandidate-Windows' for r in rows)
files={r['Filename'].replace('\\','/').lower() for r in rows}
paths=set()
for name in files:
    if '/wayfarercandidate/content/' in name:
        relative=name.split('/wayfarercandidate/content/',1)[1]
        if relative.endswith(('.uasset','.umap')):paths.add('/game/'+relative.rsplit('.',1)[0])
    elif '/engine/content/' in name and name.endswith('.uasset'):
        paths.add('/engine/'+name.split('/engine/content/',1)[1].rsplit('.',1)[0])
required={'/game/wayfarer/maps/wayfarerplay','/game/wayfarer/runtime/ui/notosanssc',
          '/engine/enginematerials/widget3dpassthrough_masked_onesided'}
# String-bound runtime resources are invisible to UE's ordinary reference graph.
for source in (LAB/'SourceData').glob('runtime-*-bindings.json'):
    required.update(x.split('.')[0].lower() for x in re.findall(r'/Game/[A-Za-z0-9_/.-]+',source.read_text(encoding='utf-8-sig')))
for source in (LAB/'Content/Wayfarer/Runtime').rglob('*.uasset'):
    required.add('/game/'+source.relative_to(LAB/'Content').with_suffix('').as_posix().lower())
for source in (LAB/'Content/Engineer216').rglob('*.uasset'):
    required.add('/game/'+source.relative_to(LAB/'Content').with_suffix('').as_posix().lower())
if plan.get('task') in ('MAIN226-interface-package','MAIN232-repair-package','MAIN233-flight-package','MAIN237-flight-visual-package','MAIN239-robot-package','MAIN245-robot-package'):
    assert len(plan['uiAssets'])==7
    for rel,digest in plan['uiAssets'].items():
        assert rel.startswith('Content/Wayfarer/Runtime/Interface225/') and sha(host/rel)==digest
        required.add('/game/'+rel.removeprefix('Content/').rsplit('.',1)[0].lower())
    if plan.get('signAssets'):
        assert len(plan['signAssets'])==23 and plan['interfaceViews']==55
        for rel,digest in plan['signAssets'].items():
            assert rel.startswith('Content/Wayfarer/Runtime/FreightArt132/Signs/SIGN_') and sha(host/rel)==digest
            required.add('/game/'+rel.removeprefix('Content/').rsplit('.',1)[0].lower())
if plan.get('task')=='MAIN237-flight-visual-package':
    assert plan['testOnly'] and not plan['desktopEligible'] and len(plan['flightAssets'])==30
    for rel,digest in plan['flightAssets'].items():
        assert rel.startswith('Content/Flight237/') and sha(host/rel)==digest
        required.add('/game/'+rel.removeprefix('Content/').rsplit('.',1)[0].lower())
    assert sha(host/'Config/DefaultGame.ini')==plan['flightConfigSha256']
if plan.get('task') in ('MAIN239-robot-package','MAIN245-robot-package'):
    assert plan['testOnly'] and not plan['desktopEligible'] and plan['robotViews']==35
    for rel,digest in plan['robotAssets'].items():
        assert rel.startswith('Content/Robot239/') and sha(host/rel)==digest
        required.add('/game/'+rel.removeprefix('Content/').rsplit('.',1)[0].lower())
    assert sha(host/'Config/DefaultGame.ini')==plan['robotConfigSha256']
    assert sha(host/('Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/WayfarerRobot245.inl' if plan['task']=='MAIN245-robot-package' else 'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/WayfarerRobot239.inl'))==plan['robotIncludeSha256']
    for rel,h in plan.get('robotCpuBufferAssets',{}).items():assert sha(host/rel)==h
if plan.get('task')=='MAIN259-desktop-package':
    from Release259 import check
    check(plan)
    for rel in plan['flightAssets']:required.add('/game/'+rel.removeprefix('Content/').rsplit('.',1)[0].lower())
if plan.get('task')=='MAIN266-client-package':
    from Client266 import check
    check(plan)
    for rel in plan['flightAssets']:required.add('/game/'+rel.removeprefix('Content/').rsplit('.',1)[0].lower())
missing=sorted(required-paths)
log=(host/'UATLogs/Log.txt').read_text(encoding='utf-8-sig',errors='replace')
errors=[line for line in log.splitlines() if re.search(r'\b(?:Error:|Fatal error|Failed to compile Material|Default Material will be used)',line)]
assert 'BUILD SUCCESSFUL' in log and not errors,errors[:5]
assert not missing,missing[:20]
assert any('shaderarchive-wayfarercandidate-pcd3d_sm6' in x for x in files),'SM6 material library missing'
assert '/game/wayfarer/maps/kestrellab' not in paths,'Comparison map should remain outside gameplay package'
assert not any('/verification/' in x or '/qa_' in x for x in paths),'Test-only assets in gameplay package'
source_baseline=read(host/'package-source-manifest.json')
if plan.get('task') in ('MAIN232-repair-package','MAIN233-flight-package','MAIN237-flight-visual-package','MAIN239-robot-package','MAIN245-robot-package'):
    # This reused host predates the already installed MAIN227 sign replacement.
    # Accept only those individually approved bytes; retain the historical manifest.
    installed=read(E/'Interface226-20261029/installed.json')
    assert installed['installed'] and installed['signAssetCount']==23
    adjusted=[]
    for relative,expected in list(source_baseline.items()):
        current=sha(LAB/relative)
        if current!=expected:
            assert current==plan['signAssets'].get(relative)==installed['signAssets'].get(relative)==sha(host/relative),relative
            adjusted.append(dict(path=relative,old=expected,installed=current))
            source_baseline[relative]=current
    (E/'RepairShipping232-20261029/installed-sign-baseline.json').write_text(json.dumps(adjusted,indent=2),encoding='utf-8')
for relative,expected in source_baseline.items():
    assert sha(LAB/relative)==expected,'Source asset changed during package: '+relative
variant=plan.get('candidateVariant','')
if plan.get('task') in ('MAIN216-engineer-r2-isolated','MAIN219-engineer-r3-isolated','MAIN222-engineer-r3-lod-isolated'):
    assert plan.get('testOnly') and not plan.get('desktopEligible') and plan['viewCount']==(18 if plan['task']=='MAIN216-engineer-r2-isolated' else 99)
    for relative,digest in plan['engineerAssets'].items():
        assert relative.startswith('Content/Engineer216/') and sha(host/relative)==digest,relative
        assert ('/game/'+relative.removeprefix('Content/').rsplit('.',1)[0]).lower() in paths,relative
if plan.get('task')=='MAIN206-cockpit-equipment-isolated':
    assert plan.get('testOnly') and not plan.get('desktopEligible') and plan['viewCount']==(82 if variant in ('cockpit-lod1','cockpit-lod2') else 40)
    for relative,digest in plan['cockpitAssets'].items():
        assert sha(host/relative)==digest,relative
        assert ('/game/'+relative.removeprefix('Content/').rsplit('.',1)[0]).lower() in paths,relative
    assert 'r.Shadow.Virtual.SMRT.TexelDitherScaleLocal=12' in (host/'Config/DefaultEngine.ini').read_text('utf-8-sig')
if variant=='engineer-material1':
    assert plan['task']=='MAIN216-engineer-r2-isolated' and host.name=='20261028-164512-62f62708' and plan['testOnly']
if variant in ('camera1','camera2'):
    assert plan['task']=='MAIN222-engineer-r3-lod-isolated' and host.name=='20261029-115808-2bd7be68' and plan['testOnly'] and not plan['desktopEligible']
    assert sha(host/'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/WayfarerEngineer219.inl')==plan['bodySha256']
if variant and variant not in ('cockpit-lod1','cockpit-lod2','engineer-material1','camera1','camera2'):
    expected_task='MAIN205-console-shadow-filter-isolated' if variant in ('shadow8','shadow9','shadow10') else 'MAIN203-console-player-isolated'
    assert plan.get('task')==expected_task and plan.get('testOnly') and not plan.get('desktopEligible')
    assert variant in ('shadow1','shadow2','shadow3','shadow4','shadow5','shadow6','shadow7','shadow8','shadow9','shadow10') and read(host/'console203-marker.json')['task']=='MAIN203'
    if variant=='shadow10':assert sha(host/'Config/DefaultEngine.ini')==plan['shadowFilterConfigSha256']
if variant in ('cockpit-lod1','cockpit-lod2'):assert plan['task']=='MAIN206-cockpit-equipment-isolated' and len(plan['cockpitAssets'])==178
revision=plan.get('packageRevision','')
if revision:
    client266=plan.get('task')=='MAIN266-client-package'
    desktop259=plan.get('task')=='MAIN259-desktop-package'
    robot245=plan.get('task')=='MAIN245-robot-package'
    robot239=plan.get('task') in ('MAIN239-robot-package','MAIN245-robot-package')
    ui226=plan.get('task')=='MAIN226-interface-package'
    flight233=plan.get('task')=='MAIN233-flight-package'
    flight237=plan.get('task')=='MAIN237-flight-visual-package'
    repair232=plan.get('task')=='MAIN232-repair-package'
    allowed_revisions=('main266-r1',) if client266 else (('main259-r2','main259-r3') if desktop259 else tuple(('main245-r' if robot245 else 'main239-r' if robot239 else 'main237-r' if flight237 else 'main233-r' if flight233 else 'main232-r' if repair232 else 'main226-r')+str(i) for i in range(1,9)) if ui226 or repair232 or flight233 or flight237 or robot239 or desktop259 else ('main213-r2','main213-r3'))
    assert revision in allowed_revisions and not variant and plan.get('isolatedCompiledOnly')
    assert host.name==('20261031-001700-ca683258' if desktop259 or client266 else '20261029-164902-511a2708' if ui226 or repair232 or flight233 or flight237 or robot239 else '20261028-150107-cb141b65')
    assert any(r.get('package')==str(host) and r.get('packageRevision')==revision and r.get('state')=='completed' and r.get('exitCode')==0 for r in receipts)
    build=read(LAB/plan['buildStatus']);assert build['exitCode']==0
    for p in (LAB/'Plugins/WayfarerRuntime/Source').rglob('*'):
        if not p.is_file():continue
        rel=p.relative_to(LAB)
        if client266 and rel.as_posix()=='Plugins/WayfarerRuntime/Source/WayfarerRuntime/WayfarerRuntime.Build.cs':
            # Client266.check verifies the sole editor-only dependency change
            # in the CPU host. The Shipping source is exactly production.
            assert sha(p)==sha(host/rel)
            continue
        if robot239 and p.name=='WayfarerPackageAudit.cpp':
            assert sha(p)==plan['robotAuditBaseSha256']==sha(Path(build['package'])/rel) and sha(host/rel)==plan['robotAuditSha256']
        else:assert sha(p)==sha(host/rel)==sha(Path(build['package'])/rel),p
target=LAB/'Builds'/('Unreal-Candidate-'+host.name+('-'+variant if variant else '')+('-'+revision if revision else ''))
assert not target.exists(),'Never overwrite an existing candidate or its saves'
shutil.copytree(host/'Package/Windows',target)
copied={}
for source in (host/'Package/Windows').rglob('*'):
    if source.is_file():
        relative=source.relative_to(host/'Package/Windows')
        value=sha(source)
        assert sha(target/relative)==value,relative
        copied[relative.as_posix()]=value
license_source=LAB/'SourceData/FreightArt132/fonts/HarmonyOS_Sans_SC/LICENSE_Fonts'
license_target=target/'Licenses/HarmonyOS_Sans/LICENSE_Fonts'
license_target.parent.mkdir(parents=True,exist_ok=True)
shutil.copy2(license_source,license_target)
copied[license_target.relative_to(target).as_posix()]=sha(license_target)
report={'task':'MAIN-131-native-package','passed':True,'host':str(host),'candidate':str(target),
        'configuration':plan.get('configuration','Development'),
        'listing':listing.name,'containerEntries':len(rows),'requiredResources':len(required),'missing':missing,
        'packagedProjectResources':len([x for x in paths if x.startswith('/game/')]),'sm6LibraryPresent':True,
        'copiedFiles':len(copied),'sourceAssetsUnchanged':True,'cookErrors':errors,'gpuVerified':False,
        'executableLaunched':False,'personalSaveAccessed':False,'desktopChanged':False,
        'zenRetryRecovered':'Failed reading oplog' in log,'fileHashes':copied}
if plan.get('testOnly'):
    report.update(testOnly=True,desktopEligible=False,isolatedTask=plan['task'])
(E/('runtime-package-verification-'+host.name+('-'+revision if revision else '')+'.json')).write_text(json.dumps(report,indent=2),encoding='utf-8')
(E/'runtime-package-verification.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
print(json.dumps({k:v for k,v in report.items() if k!='fileHashes'}))
