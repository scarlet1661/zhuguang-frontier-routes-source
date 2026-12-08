"""Publication contract for the combined cockpit, title sequence, freight pilots and hull."""
from pathlib import Path
import sys
try:
    from . import acceptance,plan
    from .builds import digest,load,safe,write
    from .helm1008 import SAVE_KEY,SAVE_SHA
except ImportError:
    import acceptance,plan
    from builds import digest,load,safe,write
    from helm1008 import SAVE_KEY,SAVE_SHA

BASE=Path('Automation/Evidence/K01HelmDesktop/normal')
OUT=Path('Automation/Evidence/IntegratedDeparture')
NORMAL=OUT/'normal-r12'
PROD=OUT/'production-r9'
ART=OUT/'production/art-carry-forward.json'
ARTSHA='db657801203d144cc6811852e3d101b413c13da2340370a7179ac2a6ef3868a9'
SELECTION=(PROD/'production-selection.json').as_posix()
BUILT=PROD/'build.json'
HOST=PROD/'effective-host-inputs.json'
CONTENT=PROD/'content-selection.json'
NATIVE=Path('Automation/Evidence/K01HelmIntegration/native-r12')
REVIEW=Path('Automation/Evidence/K01HelmIntegration/craft-r12')
R11_NATIVE=NATIVE.with_name('native-r11')
R11_REVIEW=REVIEW.with_name('craft-r11')
R10_NATIVE=NATIVE.with_name('native-r10')
R10_REVIEW=REVIEW.with_name('craft-r10')
PROGRAM=Path('Builds/Wayfarer-Playable-1009-R12/Windows')
EXE='WayfarerCandidate/Binaries/Win64/WayfarerCandidate-Win64-Shipping.exe'
BIN_SHA='ef92591f1a71e190bc66bd2bed9e113b3a3b72e0c6eb980889980580edf57cac'
SELECTION_SHA='049317bfb11c74eb874b35bd87013d549cbba4561460547f5c6223708768ae4a'
CONTENT_SHA='4557a6d5f8ff461bb86d421de7ed20c68ba0ddcb28bf24f36576322eaba716d6'
BASE_SHA='c6f6316ccd85299a44a4402755ca25029932e685b3496f5a0cd9a951d89aca5b'
FIXED=[HOST,CONTENT,ART,BUILT,NATIVE/'cooked.json',NATIVE/'installed-fit.json',NATIVE/'detail-verified.json',
       R10_NATIVE/'whole-cabin-finish-readback.json',R10_NATIVE/'whole-cabin-surfaces.json',NATIVE/'shipping-flightdeck.json',
       R10_NATIVE/'cooked.json',NATIVE.with_name('native-r9')/'cooked.json',
       REVIEW.with_name('craft-r9')/'shipping/exterior/haven/720/player-camera.json',R10_REVIEW/'entry-grab-check.json',
       R10_REVIEW/'assembly.json',R11_REVIEW/'assembly.json',R11_REVIEW/'stowage-check.json',R11_REVIEW/'overhead/geometry.json',
       R11_NATIVE/'cooked.json',R11_NATIVE/'installed-fit.json',R11_NATIVE/'shipping-flightdeck.json',REVIEW/'assembly.json',REVIEW/'well-check.json',
       R11_REVIEW/'service-well/haven/1080/player-camera.json',
       OUT/'seat-light/k55-f24/flightdeck.json']
RULES=['Tools/Workflow/integrated1009.py','Tools/Workflow/acceptance.py','Tools/Workflow/plan.py','Tools/Flight275/playable.py',
       'Tools/IntegratedDeparture/stage.py','Tools/IntegratedDeparture/stage_r11.py','Tools/IntegratedDeparture/cockpit_views.py',
       'Tools/Workflow/planned_release.py','Tools/K01HelmIntegration/stage_client.py','Tools/K01HelmIntegration/native/finish_cabin_r10.py']


def inputs(root):
    s=load(root/SELECTION)
    old=load(root/BASE/'static.json')
    acceptance.require(digest(root/BASE/'static.json')==BASE_SHA and old['version']==1008 and s['baselineVersion']==1008
        and digest(root/SELECTION)==SELECTION_SHA and not s['testOnly'] and s['baseSourceHashes']==old['sourceHashes'],
        'Wrong source selection or baseline')
    hashes=s['sourceHashes']
    delta=sorted(k for k,h in hashes.items() if old['sourceHashes'].get(k)!=h)
    acceptance.require(set(hashes)==set(s['sourcePaths']) and set(hashes)>=set(old['sourceHashes']) and delta==sorted(s['changedFiles']),
                      'Incomplete production source selection')
    for k,rel in s['sourcePaths'].items():
        path=safe(root/rel,root)
        acceptance.require(path.as_posix().endswith('/'+k) and digest(path)==hashes[k],'Production source changed: '+k)
    proof=load(root/HOST);effective={**hashes,SAVE_KEY:SAVE_SHA}
    acceptance.require(proof['sourceHashes']==effective and proof['ordinarySaveSelector']=='WayfarerDesktopProfile'
            and digest(safe(root/proof['sourcePaths'][SAVE_KEY],root))==SAVE_SHA,'Desktop / portable save selector changed')
    table=load(root/BUILT)
    acceptance.require(table['sourceHashes']==hashes and table['effectiveSourceHashes']==effective and table['sha256']==BIN_SHA
          and table['selectionSHA256']==digest(root/SELECTION) and table['effectiveHostInputSHA256']==digest(root/HOST)
          and table['contentSelectionSHA256']==digest(root/CONTENT)==CONTENT_SHA and table['baseContent']==1008
          and table['ordinarySources'] and not table['testOnly'] and table['hostRestored'],'Ordinary build provenance changed')
    return hashes,[s['sourcePaths'][k] for k in delta]


def additions(root):
    content=load(root/CONTENT)['files']
    art=load(root/ART)['files']
    acceptance.require(digest(root/ART)==ARTSHA and digest(root/CONTENT)==CONTENT_SHA
                       and len(content)==17 and len(art)==18 and not art.keys()&content.keys(),'Incorrect helper or exterior selections')
    selected={**art,**content}
    for key,v in selected.items():
        source=safe(root/v['path'],root)
        if key in art:
            acceptance.require(load(safe(v['authorManifest'],root))[Path(key).name]==v['sha256'],'Hull author manifest changed: '+key)
        acceptance.require(digest(source)==v['sha256'],'Selected content changed: '+key)
    return {k:v['sha256'] for k,v in selected.items()}


def verify_program(root,static,build):
    table=load(root/BUILT);candidate=root/PROGRAM;baseline=load(root/BASE/'static.json')
    cooked=load(root/NATIVE/'cooked.json')
    geometric=load(root/NATIVE/'detail-verified.json')
    fit=load(root/NATIVE/'installed-fit.json')
    finishes=load(root/R10_NATIVE/'whole-cabin-surfaces.json');observed=load(root/R10_NATIVE/'whole-cabin-finish-readback.json')
    old_geometry=load(root/R11_NATIVE/'cooked.json')
    original_assembly=load(root/R11_NATIVE/'shipping-flightdeck.json')
    installed=load(root/NATIVE/'shipping-flightdeck.json')
    acceptance.require(installed['modules'][:-1]==original_assembly['modules'] and
        {k:v for k,v in installed.items() if k!='modules'}=={k:v for k,v in original_assembly.items() if k!='modules'} and
        old_geometry['modules']==55 and cooked['modules']==56,'Final increment differs from the checked Ship, physical displays or pilot layout')
    source=load(root/REVIEW/'assembly.json')
    well=load(root/REVIEW/'well-check.json')
    hits=[['Inboard | Cabin air | '+n+suffix for n in ('dark throat','aimable gasper','retaining bezel')] for suffix in ('','.001')]
    acceptance.require(well['nozzleFirstHits']==hits and well['centreSpacingCm']==23.6 and
        well['gasperCentresCm']==[[666.2,157],[689.8,157]] and
        len(well['viewRays'])==5 and all(r['sampled']==4576 and r['unbackedBefore'] and not r['unbackedAfter'] for r in well['viewRays']) and
        set(well['objects'])==set(source['objects']),'Unenclosed twin-nozzle well or changed outlets')
    side=load(root/R11_REVIEW/'stowage-check.json');roof=load(root/R11_REVIEW/'overhead/geometry.json')
    acceptance.require(side['linerInwardFirstHits']==76 and side['uncoveredServiceApertureCm']==[52,22]
        and not side['handholdIntersections'] and side['testedWalletBottomRays']==189
        and roof['count']==18 and roof['minimumAxialDistanceToDoorCm']>100,
        'Sidewall aperture, chart pocket, overhead support or door clearance differs from the checked source')
    acceptance.require(cooked['source']==source['sha256']==digest(safe(source['source'],root))
      and source['baseSourceSHA256']==old_geometry['source'] and source['collections']==['R12 | Starboard gasper well']
      and set(source['objects'])==set(fit['addedParts']),'Editable source differs from the final gasper well')
    final_bindings=load(root/NATIVE/'native-surface-bindings.json')
    acceptance.require(all(all(final_bindings[m][k]==v for k,v in params.items()) for m,params in observed.items())
        and not geometric.get('updatedMaterials') and not geometric['newFinishes'],'Original cockpit material bindings changed during the incremental import')
    acceptance.require(len(finishes)==7 and {k:{a:q['after'] for a,q in v['maps'].items()} for k,v in finishes.items()}==observed
        and all(set(m)=={'BaseColor','Normal','ORM'} for m in observed.values()),'R10 surface readback differs')
    acceptance.require(cooked['glbSHA256']==fit['compiledSourceGLB'] and not fit['intersections'] and len(fit['protected'])==7
        and min(fit['closestDoorSweptBoundsCm'].values())>0 and len(fit['addedParts'])==geometric['newSourceObjects']
        and geometric['verifiedBaseSHA']==old_geometry['glbSHA256']
        and cooked['modules']==old_geometry['modules']+geometric['newNativeModules'],'Incomplete cockpit glazing, screen or door mounting proof')
    original_capture=root/REVIEW.with_name('craft-r9')/'shipping/exterior/haven/720'
    hull=load(original_capture/'player-camera.json')
    acceptance.require(hull['clientSHA256']==BIN_SHA and hull['geometry']==load(root/NATIVE.with_name('native-r9')/'cooked.json')['glbSHA256']
         and set(hull['screenshots'])=={'hull-top.png','hull-stern.png'}
         and all(digest(original_capture/k)==h for k,h in hull['screenshots'].items()),
         'Previously photographed exterior files or source no longer match the carried-forward hull')
    replaced={EXE:BIN_SHA,EXE[:-4]+'.pdb':table['pdbSHA256'],
      'WayfarerCandidate/Content/Vessels/K01/flightdeck.json':digest(root/NATIVE/'shipping-flightdeck.json')}
    for k,v in cooked['patch'].items():
        acceptance.require(digest(root/NATIVE/'cooked_patch'/k)==v['sha256'],'Native cooked payload changed: '+k)
        replaced['WayfarerCandidate/Content/Paks/'+k]=v['sha256']
    extras=additions(root)
    original=baseline['hashes']
    acceptance.require(len(replaced)==6 and replaced.keys()<=original.keys() and not extras.keys()&original.keys()
        and static['hashes']=={**original,**extras,**replaced} and static['sourceHashes']==table['sourceHashes']
        and not static['testOnly'] and static['passed'] and Path(static['root'])==candidate
        and Path(static['exe'])==candidate/EXE and build['normalExecutableSHA']==BIN_SHA
        and build['buildSHA256']==digest(root/BUILT),'Incorrect ordinary program file delta')
    for k,h in {**extras,**replaced}.items():
        acceptance.require(digest(safe(candidate/k,root))==h,'Staged binary or art diverged: '+k)


def cameras(root,previous=False):
    sys.path.insert(0,str(root/'Tools/IntegratedDeparture'))
    from cockpit_views import R11_CAPTURES,R12_CAPTURES
    return R11_CAPTURES if previous else R12_CAPTURES


def freeze(root):
    out=root/NORMAL
    _,delta=inputs(root)
    p=plan.create([SELECTION,*map(str,FIXED),*delta,*RULES],task='MAIN1009',publish=True,root=root,baseline=BASE/'static.json',
              scope_review='R12 local starboard gasper well on the inspected R11 cockpit, with its ordinary title, freight and hull.',
              surfaces=4)
    for n,d in (('acceptance-plan.json',p),('capture-plan.json',cameras(root))):
        if (out/n).exists():acceptance.require(load(out/n)==d,'Previously frozen scope differs: '+n)
        else:write(out/n,d)
    lock=acceptance.freeze(out,1009,root)
    build=dict(version=1009,testOnly=False,hostRestored=True,normalExecutableSHA=BIN_SHA,
          acceptancePlanSHA256=lock['planSHA256'],buildSHA256=digest(root/BUILT))
    verify_program(root,load(out/'static.json'),build)
    write(out/'plan.json',build)
    return p,lock


def camera_records(root,height,previous=False):
    native=R11_NATIVE if previous else NATIVE
    base=root/(R11_REVIEW if previous else REVIEW)/'shipping'
    if previous:
        groups=[base/'helm/haven/1080'] if height==1080 else [base/'flight/720',base/'displays/haven/720']
    else:
        groups=[base/'haven'/str(height)]
    expected={c['state'] for c in cameras(root,previous) if c['height']==height}
    mount=load(root/native/'cooked.json');images={};receipts={}
    for folder in groups:
        record=load(folder/'player-camera.json');data=load(folder/'phase-108.json')
        metrics=data['presentationMetrics'];bind=load(folder/'installation.json')
        acceptance.require(record['height']==height and record['rawSHA256']==digest(folder/'phase-108.json')
               and record['clientSHA256']==bind['client']==BIN_SHA and record['geometry']==bind['geometry']==mount['glbSHA256']
               and bind['package']==native.name and data['passed'] and data['actualPackagedClient'] and data['checks']
               and all(s['pass'] for s in data['checks']) and metrics['modules']==mount['modules'] and not metrics['missing']
               and not any(data[k] for k in ('osInput','nativeWindow','personalSaveAccessed')) and record['screenshots']==bind['views'],
               'Invalid actual cockpit/exterior capture: '+str(folder))
        samples={s['view']:s for s in metrics['samples']}
        if not previous:
            old_view=root/R11_REVIEW/'service-well/haven/1080'
            before=load(old_view/'player-camera.json')
            old_sample=load(old_view/'phase-108.json')['presentationMetrics']['samples'][0]
            current=samples['starboard-gaspers']
            acceptance.require(before['geometry']==load(root/R11_NATIVE/'cooked.json')['glbSHA256'] and
                before['screenshots']['starboard-gaspers.png']==digest(old_view/'starboard-gaspers.png') and
                all(current[k]==old_sample[k] for k in ('eye','rotation','fov','view','seated')) and
                record['cameraSignature']==before['cameraSignature'],'Gasper close-up has a different original camera')
        acceptance.require(set(record['screenshots'])=={s+'.png' for s in samples},'Mismatch between camera poses and screenshots')
        for k,h in record['screenshots'].items():
            name=Path(k).stem;p=safe(folder/k,root)
            acceptance.require(name in expected and name not in images and digest(p)==h,'Missing or unexpected original photo')
            images[name]=p.relative_to(base).as_posix()
        for p in ('player-camera.json','phase-108.json','installation.json'):
            receipts[(folder/p).relative_to(root).as_posix()]=digest(folder/p)
        if 'docked-instruments' in samples:
            a,b=samples['docked-instruments'],samples['flight-instruments']
            acceptance.require(a['seated'] and b['seated'] and a['dock']=='haven' and not a['cruise'] and not b['dock'] and b['cruise']
                 and all(a[k]==b[k] for k in ('eye','rotation','fov'))
                 and all(a[k] and b[k] for k in ('flight','berth','cargo','navigation')) and a['flight']!=b['flight'],
                 'Docked to flight physical screens did not follow the session at a single seat viewpoint')
        if 'departed' in samples:
            a,b=samples['forward'],samples['departed']
            acceptance.require(a['dock']=='outer_hub' and not a['cruise'] and not b['dock'] and b['cruise'] and b['seated'],
                               'Pilot did not actually depart')
    acceptance.require(expected==images.keys(),'Incomplete release views')
    result=dict(passed=True,sha256=BIN_SHA,pid=None,testOnly=False,personalSaveAccessed=False,osInput=False,nativeWindows=0,
                output=str(base),resolution=[height*16//9,height],helmActive=True,screenshots=images,rawReceipts=receipts)
    if previous:
        result['departed']=height==720
    else:
        original=camera_records(root,height,previous=True)
        result['departed']=original['departed']
        result['inheritedCockpit']=dict(package=R11_NATIVE.name,output=original['output'],screenshots=original['screenshots'],
                                        rawReceipts=original['rawReceipts'],departureReused=original['departed'])
    return result


def verify_camera(root,client,height):
    acceptance.require(client==camera_records(root,height),'Ordinary driver or exterior photos differ from original evidence')


def verify_session(root,name,file):
    r=load(file)
    if name=='normal-entry':
        m=r['metrics']
        acceptance.require(r['passed'] and r['exe']==BIN_SHA and m['frameCount']==135 and m['inputFrame']==84
               and m['gateway']=='local' and m['maxEyeShiftCm']<.01 and m['maxTurnDegrees']<.01,
               'Actual local title sequence or handover differs')
    else:
        current=BIN_SHA
        if 'reuse' in r:
            check=safe(root/r['reuse'],root)
            proof=load(check)
            previous=safe(root/proof['priorReceipt'],root)
            old=load(root/OUT/'production/effective-host-inputs.json')['sourceHashes']
            new=load(root/HOST)['sourceHashes']
            diff={k for k in old if old[k]!=new[k]}
            actual_content=lambda f:{k:v['sha256'] for k,v in load(f)['files'].items()}
            acceptance.require(digest(check)==r['reuseSHA256'] and proof['comparisonPassed'] and proof['candidateExecutable']==BIN_SHA
                and digest(previous)==proof['priorReceiptSHA256'] and set(old)==set(new) and set(proof['changedSources'])==diff
                and {Path(k).name for k in diff}=={'HelmInstallAudit.inl','WayfarerCabinPresentation.cpp','WayfarerInstrument225.h','WayfarerKestrelDisplayFace.inl'}
                and actual_content(root/CONTENT)==actual_content(root/OUT/'production/content-selection.json'),
                'Cannot reuse network evidence with modified runtime, launchers or server code')
            current=proof['testedExecutable'];r=load(previous)
        acceptance.require(name=='transaction-recovery' and r['passed'] and r['executable']==current and r['physicalPCs']==1
          and r['clients']==2 and r['serverReceipts']==2 and r['netPerPilot']==1540
          and r['paidWhileAOffline']=='B' and r['lostCommittedReceipt']==r['replayedReceipt']
          and len({row['berth'] for row in r['inbound'].values()})==2 and r['replayedReceipt']['receiptId'],
          'Two-pilot berth assignment or exactly-once delivery not demonstrated')
        start=load(safe(root/r['ordinaryTwoPilotStartup'],root))
        acceptance.require(start['exeSha256']==current and start['shippingClients']==2 and not start['packageAudit']
            and start['distinctBootstrapConnections'] and start['duplicateHostRefused'] and start['releasedPortAfterBothClientsClosed'],
            'Ordinary two-pilot launcher startup failed')


def finish(root,judgement,entry,freight):
    out=root/NORMAL
    scope,lock=freeze(root)
    acceptance.require(judgement.strip(),'Missing art review')
    checks={};images=[]
    def bind(name,p,*keys):
        checks[name]=dict(receipt=str(p),sha256=digest(p),assertions=['/'+k for k in keys])
    for height in (720,1080):
        f=out/f'client{height}.json';r=camera_records(root,height);write(f,r)
        bind('affected-client-'+str(height),f,'helmActive')
        if height==720:bind('flight-handoff',f,'departed')
        for name,rel in r['screenshots'].items():
            image=safe(Path(r['output'])/rel,root)
            images.append(dict(state=name,height=height,path=str(image),sha256=digest(image),sourceReceipt=str(f)))
    for name,p in [('normal-entry',entry),('transaction-recovery',freight)]:
        path=safe(root/p,root)
        if name=='transaction-recovery' and 'comparisonPassed' in load(path):
            summary=out/'network-reuse.json'
            write(summary,dict(passed=True,reuse=path.relative_to(root).as_posix(),reuseSHA256=digest(path)))
            path=summary
        verify_session(root,name,path)
        bind(name,path,'passed')
    write(out/'workflow.json',dict(passed=True,verifiedInputs=True,inputHashes=scope['inputs']))
    write(out/'native.json',dict(passed=True,compiledAndIntegrated=True,sourceHashes=scope['sourceHashes']))
    bind('workflow-tests',out/'workflow.json','verifiedInputs');bind('focused-native',out/'native.json','compiledAndIntegrated')
    acceptance.require(scope['requiredChecks'].keys()==checks.keys(),'Release coverage mismatch')
    visual=out/'visual-review.json';write(visual,dict(passed=True,sha256=BIN_SHA,images=images,judgement=judgement))
    write(out/'acceptance.json',dict(planSHA256=lock['planSHA256'],visualReview=str(visual),checks=checks))
    write(out/'acceptance-verified.json',acceptance.verify(out,1009,root))
