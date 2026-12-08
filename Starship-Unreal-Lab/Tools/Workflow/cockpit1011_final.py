"""Verify the agreed cockpit refinements on top of the scoped, ordinary R18 cockpit."""
from importlib import import_module
from pathlib import Path
import sys

try:
    from . import cockpit1011 as first, plan, acceptance
    from .builds import LAB, load, digest, write, safe
except ImportError:
    import cockpit1011 as first, plan, acceptance
    from builds import LAB, load, digest, write, safe

ART, OUT, BASE, EXE, CONFIG, HASH = first.ART, first.OUT, first.BASE, first.EXE, first.CONFIG, first.HASH
NORMAL, NATIVE, MODEL = OUT/'normal-r19', ART/'native-r19', ART/'craft-r19/assembly.json'
STAGE = Path('Builds/Wayfarer-Playable-1011-R19/Windows')
RULES = first.RULES + ['Tools/Workflow/cockpit1011_final.py', 'Tools/IntegratedDeparture/cockpit_roof_revision.py',
         'Tools/IntegratedDeparture/cockpit_r19_desktop.py', 'Tools/K01HelmIntegration/craft/r19_seat_materials.py',
         'Tools/K01HelmIntegration/native/ue_finish_cabin_r9.py','Tools/K01HelmIntegration/craft/r19_console_coating.py',
         'Tools/Workflow/planned_release.py']
REVISION='r19'
VERSION=1011


def select_revision(revision):
    global NORMAL,NATIVE,MODEL,STAGE,REVISION,VERSION,BASE
    if revision not in ('r19','r20','r21','r22'):raise ValueError('Unexpected cockpit refinement')
    REVISION=revision
    VERSION=1012 if revision=='r22' else 1011
    BASE=OUT/'normal-r21' if revision=='r22' else first.BASE
    NORMAL=OUT/('normal-'+revision)
    NATIVE=ART/('native-'+revision)
    MODEL=ART/('craft-'+revision)/'assembly.json'
    folder='Wayfarer-Playable-1012' if revision=='r22' else 'Wayfarer-Playable-1011-'+revision.upper()
    STAGE=Path('Builds')/folder/'Windows'


def integration():
    sys.path.insert(0,str(LAB/'Tools/IntegratedDeparture'))
    pipeline=import_module('cockpit_roof_revision')
    if pipeline.NEW!=REVISION:pipeline.select_revision(REVISION)
    return pipeline


def files(root):
    model=load(root/MODEL)
    additions=[first.NORMAL/'static.json', MODEL, safe(Path(model['source']),root).relative_to(root),
               NATIVE/'cooked.json', NATIVE/'reimport-verified.json', NATIVE/'installed-fit.json',
               NATIVE/'shipping-flightdeck.json']
    if model.get('finishMaterials'):
        additions.extend([NATIVE/'whole-cabin-surfaces.json',NATIVE/'whole-cabin-finish-readback.json'])
    rules=list(RULES)
    if REVISION=='r22':
        additions[0]=BASE/'static.json'
        additions.extend([BASE/'installed.json', BASE/'acceptance-verified.json',
                          OUT/'desktop-entry-r21/capture-source.json', ART/'native-r21/cooked.json',
                          ART/'craft-r22/inspection/pedal-source.json'])
        return [p.as_posix() for p in additions]+rules
    for predecessor in range(19,int(REVISION[1:])):
        rev='r'+str(predecessor)
        prev=ART/('craft-'+rev)/'assembly.json';old=ART/('native-'+rev)
        additions.extend([OUT/('normal-'+rev)/'static.json',prev,Path(load(root/prev)['source']).relative_to(root),
              old/'cooked.json',old/'installed-fit.json',old/'reimport-verified.json',old/'shipping-flightdeck.json',
              old/'whole-cabin-surfaces.json',old/'whole-cabin-finish-readback.json'])
    if REVISION in ('r20','r21'):
        rules.extend('Tools/K01HelmIntegration/craft/'+name for name in
                     ('r20_finishes.py','r20_foot_finish.py','r20_dispatch_card.py'))
    if REVISION=='r21':
        rules.extend(('Tools/IntegratedDeparture/verify_liner_coverage.py',
                      'Tools/K01HelmIntegration/craft/check_starboard_liner_photo.py'))
        additions.extend((ART/'craft-r21/inspection/native-wall-coverage.json',
                          ART/'craft-r21/inspection/real-wall-colour.json'))
    return first.files(root)+[p.as_posix() for p in additions]+[s for s in rules if s not in first.RULES]


def verify_program(root,static,build):
    revision='r22' if static['version']==1012 else Path(static['root']).parent.name.split('-')[-1].lower()
    select_revision(revision)
    if revision=='r22':
        prior=load(root/BASE/'static.json')
        published=load(root/BASE/'installed.json')
        if (digest(root/BASE/'static.json')!='2a1b501e6133f40b19a68d34ae2be9039dc7ddecc87d4eb315eccebd92388c4c'
                or digest(root/BASE/'installed.json')!='88b6ac1aa5f9e08abdd54cca50edbcc4325f6676893b249514613cd07b767fcc'
                or not published['installed'] or prior['hashes']!=published['hashes']
                or prior['version']!=1011 or prior['hashes'][EXE]!=HASH or build['normalExecutableSHA']!=HASH):
            raise ValueError('R22 requires the accepted R21 desktop package')
    elif revision=='r19':
        prior=load(root/first.NORMAL/'static.json')
        first.verify_program(root,prior,build)
    else:
        prior=load(root/OUT/('normal-r'+str(int(revision[1:])-1))/'static.json')
        verify_program(root,prior,build)
        select_revision(revision)
    pipeline=integration()
    model,cook=pipeline.verify_art()
    mount=load(root/NATIVE/'shipping-flightdeck.json')
    old=load(root/ART/('native-'+pipeline.OLD)/'shipping-flightdeck.json')
    touched={r['module'] for r in model['changes']}
    if (dict(mount,modules=[])!=dict(old,modules=[]) or len(mount['modules'])!=len(old['modules']) or
            any(b!=(dict(a,triangles=b['triangles']) if a['name'] in touched else a)
                for a,b in zip(old['modules'],mount['modules']))):
        raise ValueError('An unrelated existing cockpit structure changed')
    repaired=load(root/NATIVE/'reimport-verified.json')
    names=set(model.get('finishMaterials',[]))
    measured=load(root/NATIVE/'whole-cabin-finish-readback.json') if names else {}
    if set(measured)!=names or repaired.get('finishMaterials',{})!=measured:
        raise ValueError('Authored and native seat finish differ')
    if REVISION=='r19' and names!={'K01 upholstery | headrest central panel and cheeks','K01 upholstery | reinforced slate bias panel',
                                  'Field | pore-finished service console -1','Field | pore-finished service console 1'}:
        raise ValueError('R19 includes exactly four private materials')
    delta={CONFIG:digest(root/NATIVE/'shipping-flightdeck.json')}
    for name,v in cook['patch'].items():
        if digest(root/NATIVE/'cooked_patch'/name)!=v['sha256']:raise ValueError('Cockpit container differs')
        delta['WayfarerCandidate/Content/Paks/'+name]=v['sha256']
    dest=root/STAGE
    if (len(delta)!=4 or not delta.keys()<=prior['hashes'].keys()
            or static!=dict(prior,version=VERSION,root=str(dest),exe=str(dest/EXE),launcher=str(dest/'逐光.exe'),hashes={**prior['hashes'],**delta})
            or any(digest(dest/k)!=v for k,v in delta.items()) or digest(dest/EXE)!=HASH):
        raise ValueError('Unexpected final production or content')
    if revision=='r22':
        pedal='Reference rack, pedal shaft and side stations'
        changed=[dict(object=pedal,module='Instrument rack and side tables',action='edit')]
        fit=load(root/NATIVE/'installed-fit.json')
        if (model['changes']!=changed or names or fit['changedSurfaceTriangles']!={pedal:56}
                or min(fit['entryCapsuleBoundsClearanceCm'],fit['footTrayAndShoeBoundsClearanceCm'])<=0):
            raise ValueError('R22 must preserve the installed deck and clear the entry and pedal controls')
    if REVISION=='r21':
        coverage=load(root/ART/'craft-r21/inspection/native-wall-coverage.json')
        colour=load(root/ART/'craft-r21/inspection/real-wall-colour.json')
        if (coverage['native']!='r21' or coverage['holes'] or coverage['samples']!=42797 or
                not colour['passed'] or colour['before']!='R19' or max(colour['maxChannelDelta'])>=18):
            raise ValueError('The right-hand liner has not recovered its complete native and photographed surface')


def camera_record(root,height):
    pipeline=integration()
    names=pipeline.affected(height)
    if not names:
        if height!=720:raise ValueError('No final visual evidence')
        if REVISION=='r19':
            previous=first.camera_record(root,height)
        else:
            previous_revision=REVISION
            select_revision('r'+str(int(previous_revision[1:])-1))
            previous=camera_record(root,height)
            select_revision(previous_revision)
        return {**previous,'outsideRevisedMeshAndMaterialFrusta':True}
    folder=root/ART/('craft-'+REVISION)/'shipping/haven'/str(height)
    cam=load(folder/'player-camera.json')
    raw=load(folder/'phase-108.json')
    install=load(folder/'installation.json')
    geom=load(root/NATIVE/'cooked.json')
    samples={r['view']:r for r in raw['presentationMetrics']['samples']}
    if (cam['rawSHA256']!=digest(folder/'phase-108.json') or cam['geometry']!=geom['glbSHA256']
            or cam['clientSHA256']!=HASH or cam['height']!=height or install['views']!=cam['screenshots']
            or install['client']!=HASH or install['geometry']!=geom['glbSHA256'] or install['package']!='native-'+REVISION
            or set(names)!=samples.keys() or {n+'.png' for n in names}!=cam['screenshots'].keys()
            or raw['presentationMetrics']['modules']!=geom['modules'] or raw['presentationMetrics']['missing']
            or not raw['passed'] or not raw['actualPackagedClient'] or not raw['checks'] or not all(c['pass'] for c in raw['checks'])
            or any(raw[k] for k in ('osInput','nativeWindow','personalSaveAccessed'))
            or any(digest(folder/k)!=v for k,v in cam['screenshots'].items())):
        raise ValueError('Final release photos are incomplete')
    if REVISION=='r22':
        actions={row['name'] for row in raw['checks'] if row['pass']}
        if not {'capsule sweeps the open original cabin doorway','original seat and automatic K01 installation',
                'leave and retake original seat','ordinary title continue'}<=actions:
            raise ValueError('Incomplete player passage and seat checks')
    return dict(passed=True,normalEntry=all(s['dock']=='haven' for s in samples.values()),helmActive=True,
                sha256=HASH,pid=None,osInput=False,personalSaveAccessed=False,nativeWindows=0,testOnly=False,
                resolution=[height*16//9,height],output=str(folder),geometry=cam['geometry'],
                rawSHA256=cam['rawSHA256'],screenshots=cam['screenshots'])


def freeze(root):
    out=root/NORMAL
    p=plan.create(files(root),task=f'MAIN{VERSION}',publish=True,surfaces=4,baseline=BASE/'static.json',
                  scope_review='Editable K01 cockpit with reviewed '+REVISION.upper()+' finish and mounting corrections.',root=root)
    states={h:integration().affected(h) or first.VIEWS[h] for h in (1080,720)}
    for name,data in [('acceptance-plan.json',p),('capture-plan.json',[dict(height=h,state=n) for h,ns in states.items() for n in ns])]:
        path=out/name
        if path.exists() and load(path)!=data: raise ValueError('Frozen final revision changed: '+name)
        if not path.exists():write(path,data)
    lock=acceptance.freeze(out,VERSION,root)
    build=dict(version=VERSION,testOnly=False,hostRestored=True,normalExecutableSHA=HASH,acceptancePlanSHA256=lock['planSHA256'])
    verify_program(root,load(out/'static.json'),build)
    write(out/'plan.json',build)
    return p,lock


def verify_voyage(root):
    out=root/NORMAL
    voyage=load(out/'underway.json')
    b,a=[Path(v) for v in voyage['source']]
    voyage_geometry=load(a/'player-camera.json')['geometry']
    final_geometry=load(root/NATIVE/'cooked.json')['glbSHA256']
    if voyage.get('reusedFrom'):
        pipeline=integration()
        prev=load(root/OUT/'normal-r20/underway.json')
        samples=load(a/'phase-108.json')['presentationMetrics']['samples']
        if (REVISION!='r21' or voyage!=dict(prev,reusedFrom='r20',changedGeometryOutOfBothViews=True,finalGeometry=final_geometry)
                or not all(pipeline.outside_frustum(bbox,s) for s in samples for bbox in pipeline.revised_regions())):
            raise ValueError('The retained flight views do not establish equivalent coverage')
        final_geometry=load(root/ART/'native-r20/cooked.json')['glbSHA256']
    if (not voyage['matchedCamera'] or not voyage['realDeparted'] or
            voyage['images']!=[digest(v/'departed.png') for v in (b,a)]
            or [voyage['beforeRawSHA256'],voyage['afterRawSHA256']]!=[digest(v/'phase-108.json') for v in (b,a)]
            or voyage_geometry!=final_geometry):
        raise ValueError('North Hub cockpit finish comparison unavailable')


def finish(root,judgement,review):
    out=root/NORMAL
    p,lock=freeze(root)
    if not judgement.strip() or review['status']!='reviewed' or not review['maxReviewed']:
        raise ValueError('Final cockpit requires the primary visual judgement and actual personal Max review')
    if REVISION=='r22':
        entry=root/OUT/'desktop-entry-r21'
        prior=load(entry/'capture-source.json')
        # The menus and the executable are inherited, while normal R22 cockpit access is exercised anew.
        if (not prior['passed'] or prior['exeSHA256']!=HASH or
                prior['videoSHA256']!=digest(entry/'review/launch-to-helm-1080p.mp4') or
                prior['nativeReceiptSHA256']!=digest(entry/'shipping/local/receipt.json') or
                prior['metrics']['frameCount']!=135 or prior['metrics']['inputFrame']!=84):
            raise ValueError('The inherited desktop session-entry proof is incomplete')
    else:
        verify_voyage(root)
    checks={}; images=[]
    def bind(name,path,field):
        checks[name]=dict(receipt=str(path),sha256=digest(path),assertions=['/'+field])
    for h in (1080,720):
        cam=camera_record(root,h);path=out/f'client{h}.json';write(path,cam)
        bind(f'affected-client-{h}',path,'helmActive')
        if h==1080:bind('normal-entry',path,'normalEntry')
        for name,sha in cam['screenshots'].items():
            images.append(dict(state=Path(name).stem,height=h,path=str(Path(cam['output'])/name),
                sha256=sha,sourceReceipt=str(path)))
    for check,name,binding,fact in [('focused-native','native.json',{'sourceHashes':p['sourceHashes']},'geometryVerified'),
            ('workflow-tests','workflow.json',{'inputHashes':p['inputs']},'allInputsVerified')]:
        path=out/name;write(path,dict(passed=True,**binding,**{fact:True}));bind(check,path,fact)
    if checks.keys()!=p['requiredChecks'].keys():raise ValueError('Unexpected final release checks')
    visual=out/'visual-review.json'
    write(visual,dict(passed=True,sha256=HASH,images=images,judgement=judgement,maxReview=review))
    write(out/'acceptance.json',dict(planSHA256=lock['planSHA256'],checks=checks,visualReview=str(visual)))
    write(out/'acceptance-verified.json',acceptance.verify(out,VERSION,root))
