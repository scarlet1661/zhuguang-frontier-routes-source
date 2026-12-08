"""Verify the art-only desktop update against the already installed ordinary 1009 program."""
from pathlib import Path
try:
    from . import plan,acceptance
    from .builds import digest,load,safe,write
except ImportError:
    import plan,acceptance
    from builds import digest,load,safe,write

OUT=Path('Automation/Evidence/IntegratedDeparture')
BASE=OUT/'normal-r12'
NORMAL=OUT/'normal-r14'
ART=Path('Automation/Evidence/K01HelmIntegration')
EXE='WayfarerCandidate/Binaries/Win64/WayfarerCandidate-Win64-Shipping.exe'
CONFIG='WayfarerCandidate/Content/Vessels/K01/flightdeck.json'
HASH='ef92591f1a71e190bc66bd2bed9e113b3a3b72e0c6eb980889980580edf57cac'
BASE_STATIC='2062cb1bbe493c378002c19bb268d2dc09883cdfcc4718fdcb73a15b059fa0dd'
BASE_INSTALLED='e88a6c55f8023023b53cce2c15642fa76a82635c73ab22c997de246ff0386380'
RULES=['Tools/Workflow/cockpit1010.py','Tools/Workflow/plan.py','Tools/Workflow/acceptance.py','Tools/Flight275/playable.py',
       'Tools/IntegratedDeparture/stage_r13.py','Tools/IntegratedDeparture/stage_r14.py',
       'Tools/IntegratedDeparture/cockpit_repair_views.py','Tools/IntegratedDeparture/desktop_cockpit_repair.py',
       'Tools/K01HelmIntegration/native/reimport_modules.py','Tools/K01HelmIntegration/native/export_repaired_modules.py']
VIEWS={720:('starboard-gaspers',),1080:('port-brow-end','starboard-brow-end','demist-service-clean','heels-clean',
       'starboard-screen-pillar','port-screen-pillar','over-shoulder-clean','starboard-gaspers','look-port','look-starboard')}

def files(root,revision='r14'):
    result=[BASE/'static.json',BASE/'installed.json',ART/'craft-r13/assembly.json',ART/'craft-r14/assembly.json',
            ART/'native-r13/detail-verified.json',ART/'native-r14/reimport-verified.json']
    for n in ('r13','r14'):
        result.extend(ART/('native-'+n)/suffix for suffix in ('cooked.json','installed-fit.json','shipping-flightdeck.json'))
        src=Path(load(root/ART/('craft-'+n)/'assembly.json')['source']).resolve(strict=True)
        result.append(src.relative_to(root))
    if revision in ('r15','r16','r17'):
        result.extend((NORMAL/'static.json',Path('Tools/IntegratedDeparture/cockpit_r15.py')))
        revisions=('r15','r16','r17')
        for n in revisions[:revisions.index(revision)+1]:
            model_path=ART/('craft-'+n)/'assembly.json'
            model=load(root/model_path);native=ART/('native-'+n)
            result.extend((model_path,native/'reimport-verified.json',native/'cooked.json',
                native/'installed-fit.json',native/'shipping-flightdeck.json',Path(model['source']).relative_to(root)))
        if revision in ('r16','r17'):
            result.extend((OUT/'normal-r15/static.json',ART/'craft-r15/shipping/haven/1080/player-camera.json'))
        if revision=='r17':
            result.extend((OUT/'normal-r16/static.json',OUT/'normal-r16/final-camera-set.json'))
    return [p.as_posix() for p in result]+RULES


def verify_program(root,static,build):
    require=acceptance.require
    dirname=Path(static['root']).parent.name
    if dirname in ('Wayfarer-Playable-1010-R15','Wayfarer-Playable-1010-R16','Wayfarer-Playable-1010-R17'):
        revision=dirname[-3:].lower(); oldrev={'r15':'r14','r16':'r15','r17':'r16'}[revision]
        previous=load(root/OUT/('normal-'+oldrev)/'static.json')
        verify_program(root,previous,build)
        new=root/ART/('native-'+revision); preceding=root/ART/('native-'+oldrev)
        cook=load(new/'cooked.json');fit=load(new/'installed-fit.json');repair=load(new/'reimport-verified.json')
        model=load(root/ART/('craft-'+revision)/'assembly.json')
        actual=load(new/'shipping-flightdeck.json')
        original=load(preceding/'shipping-flightdeck.json')
        require(repair['passed'] and repair['edits']==model['changes'] and fit['compiledSourceGLB']==cook['glbSHA256']==repair['geometry']
            and repair['originalGeometry']==load(preceding/'cooked.json')['glbSHA256']
            and digest(safe(Path(model['source']),root))==model['sha256']==cook['source']
            and not fit['intersections'] and min(fit['closestDoorSweptBoundsCm'].values())>0
            and dict(actual,modules=[])==dict(original,modules=[]) and len(actual['modules'])==len(original['modules'])
            and all(v['unchanged']>0 and v['updated'] for v in repair['originalAssets'].values()),revision+' in-place correction differs')
        if revision=='r16':
            camera_record(root,1080,'r15')
        if revision=='r17':
            retained=load(root/OUT/'normal-r16/final-camera-set.json')
            require(retained['passed'] and len(retained['images'])==6 and
                retained['geometry']==load(preceding/'cooked.json')['glbSHA256'] and
                all(digest(Path(v['path']))==v['sha256'] for v in retained['images'].values()),'R16 photographs could not be carried forward')
        selected={CONFIG:digest(new/'shipping-flightdeck.json')}
        for name,data in cook['patch'].items():
            require(digest(new/'cooked_patch'/name)==data['sha256'],'R15 container differs')
            selected['WayfarerCandidate/Content/Paks/'+name]=data['sha256']
        dest=root/'Builds'/dirname/'Windows'
        require(len(selected)==4 and selected.keys()<=previous['hashes'].keys()
            and static==dict(previous,root=str(dest),exe=str(dest/EXE),launcher=str(dest/'逐光.exe'),hashes={**previous['hashes'],**selected})
            and all(digest(dest/k)==h for k,h in selected.items()) and digest(dest/EXE)==HASH,'Incorrect R15 Shipping selection')
        return
    old=load(root/BASE/'static.json'); installed=load(root/BASE/'installed.json')
    require(digest(root/BASE/'static.json')==BASE_STATIC and digest(root/BASE/'installed.json')==BASE_INSTALLED
        and installed['installed'] and installed['hashes']==old['hashes'],'R12 installed baseline changed')
    new=root/ART/'native-r14'; prior=root/ART/'native-r13'
    r13=load(prior/'detail-verified.json');r14=load(new/'reimport-verified.json')
    package=load(new/'cooked.json')
    for n,rev in ((prior,'r13'),(new,'r14')):
        model=load(root/ART/('craft-'+rev)/'assembly.json')
        cook=load(n/'cooked.json');fit=load(n/'installed-fit.json')
        require(digest(safe(Path(model['source']),root))==model['sha256']==cook['source']
                and fit['compiledSourceGLB']==cook['glbSHA256'] and not fit['intersections']
                and min(fit['closestDoorSweptBoundsCm'].values())>0,'Authored cockpit, glass fit or door clearance changed')
    replacements=load(root/ART/'craft-r14/assembly.json')['changes']
    require(r14['passed'] and r14['edits']==replacements and r14['geometry']==package['glbSHA256']
      and r14['originalGeometry']==load(prior/'cooked.json')['glbSHA256']
      and r13['verifiedBaseSHA']==load(root/ART/'native-r12/cooked.json')['glbSHA256']
      and r13['newNativeModules']==2 and r13['newFinishes']==0 and all(v>0 for v in r13['unchangedFiles'].values())
      and all(v['unchanged']>0 and v['updated'] for v in r14['originalAssets'].values()),'Incomplete native replacement evidence')
    assembly=load(new/'shipping-flightdeck.json')
    original=load(root/ART/'native-r12/shipping-flightdeck.json')
    retired=load(root/ART/'craft-r13/assembly.json')['retire']
    require(retired==[f'part_{i:05d}' for i in (1172,1173,1174,1175,2283,2284,2285,2286)]
        and assembly['retire']==original['retire']+retired and len(assembly['modules'])==package['modules']==58
        and dict(assembly,modules=[],retire=[])==dict(original,modules=[],retire=[]),'Unexpected cockpit equipment or retirement')
    replacements={CONFIG:digest(new/'shipping-flightdeck.json')}
    for name,rec in package['patch'].items():
        require(digest(new/'cooked_patch'/name)==rec['sha256'],'Cooked cockpit container changed')
        replacements['WayfarerCandidate/Content/Paks/'+name]=rec['sha256']
    candidate=root/'Builds/Wayfarer-Playable-1010/Windows'
    require(len(replacements)==4 and replacements.keys()<=old['hashes'].keys() and static['hashes']=={**old['hashes'],**replacements}
        and Path(static['root'])==candidate and Path(static['exe'])==candidate/EXE and static['version']==1010
        and static['sourceHashes']==old['sourceHashes'] and not static['testOnly'] and static['passed']
        and build['normalExecutableSHA']==old['hashes'][EXE]==HASH==digest(candidate/EXE),'Unexpected desktop change outside cockpit')
    require(all(digest(candidate/k)==v for k,v in replacements.items()),'Staged payload differs from authored cockpit')


def photograph_names(root,revision):
    if revision=='r14':return VIEWS
    if revision=='r17':return {720:['port-screen-pillar'],1080:['demist-service-clean','port-brow-end']}
    if revision=='r16':
        names={r['object'] for r in load(root/ART/'craft-r16/assembly.json')['changes']}
        return {720:['port-screen-pillar'],1080:['port-screen-pillar']+(['starboard-screen-pillar'] if 'Sidewall | folded deck return' in names else [])+['over-shoulder-clean']}
    changes=load(root/ART/'craft-r15/assembly.json')['changes']
    names=['demist-service-clean']
    for r in changes:
        if r['object']=='Binnacle | moulded brow end return':names.append('port-brow-end')
        if r['object']=='Binnacle | moulded brow end return.001':names.append('starboard-brow-end')
    return {720:VIEWS[720],1080:names}


def camera_record(root,height,revision='r14'):
    carried=revision in ('r15','r17') and height==720
    mounted={'r15':'r14','r17':'r16'}[revision] if carried else revision
    folder=root/ART/(('craft-'+mounted+'/shipping/haven') if mounted!='r14' else 'craft-r14/r14/haven')/str(height)
    r=load(folder/'player-camera.json');raw=load(folder/'phase-108.json'); mount=load(folder/'installation.json')
    mounted='native-'+mounted
    geom=load(root/ART/mounted/'cooked.json')
    v=raw['presentationMetrics'];samples={a['view']:a for a in v['samples']}
    if (r['clientSHA256']!=HASH or r['geometry']!=geom['glbSHA256'] or v['modules']!=geom['modules']
      or mount['client']!=HASH or mount['geometry']!=r['geometry'] or mount['package']!=mounted or r['height']!=height
      or r['rawSHA256']!=digest(folder/'phase-108.json') or mount['views']!=r['screenshots'] or set(samples)!=set(photograph_names(root,revision)[height])
      or {s+'.png' for s in samples}!=r['screenshots'].keys() or not all(digest(folder/n)==h for n,h in r['screenshots'].items())
      or v['missing'] or not raw['actualPackagedClient'] or not raw['passed'] or not raw['checks'] or not all(k['pass'] for k in raw['checks'])
      or any(raw[k] for k in ('personalSaveAccessed','osInput','nativeWindow'))):raise ValueError('Ordinary Shipping photos missing or mismatched')
    if carried and revision=='r15':
        import math
        # The reused camera faces the original air vents. Prove the entire bounds of
        # the repaired members, before AND after, are beyond one horizontal clip plane.
        eye=(634,128); dx,dy=44.,93.25;length=math.hypot(dx,dy);dx/=length;dy/=length;t=math.tan(math.radians(55)/2)
        changes={r['object'] for r in load(root/ART/'craft-r15/assembly.json')['changes']}
        for native in ('native-r14','native-r15'):
            for ob in load(root/ART/native/'source-map.json')['objects']:
                if ob['object'] not in changes:continue
                lo,hi=ob['nativeBounds']
                # Editable source-map is Blender (x,y,z), so UE y = -y.
                points=[(x-eye[0],-y-eye[1]) for x in (lo[0],hi[0]) for y in (lo[1],hi[1])]
                if not any(all(sign*(-dy*x+dx*y)>t*(dx*x+dy*y)+8 for x,y in points) for sign in (-1,1)):
                    raise ValueError('R15 edited a component within the recorded gasper field of view')
    if carried and revision=='r17':
        import itertools, math, numpy as np
        eye=np.array([556.21,-138.65,167.70]); target=np.array([646.19,-167.98,135.40])
        f=target-eye;f/=np.linalg.norm(f);side=np.cross([0,0,1],f);side/=np.linalg.norm(side)
        for rev in ('r16','r17'):
            rows=load(root/ART/('native-'+rev)/'source-map.json')['objects']
            item=next(v for v in rows if v['object']=='Binnacle | moulded brow end return')
            lo,hi=item['nativeBounds'];p=np.asarray(list(itertools.product(*zip(lo,hi))))*[1,-1,1]-eye
            pixels=640*(1+(p@side)/(p@f)/math.tan(math.radians(57)/2))
            if np.any(p@f<=0) or pixels.min()<1281:raise ValueError('The corrected cap reaches the R16 720p frame')
    return dict(passed=True,normalEntry=all(a['dock']=='haven' for a in samples.values()),helmActive=True,sha256=HASH,
        pid=None,osInput=False,personalSaveAccessed=False,nativeWindows=0,testOnly=False,resolution=[height*16//9,height],
        output=str(folder),geometry=r['geometry'],rawSHA256=r['rawSHA256'],screenshots=r['screenshots'],reusedOutsideRepairFrustum=carried)


def freeze(root,revision='r14'):
    out=root/OUT/('normal-'+revision)
    p=plan.create(files(root,revision),task='MAIN1010',publish=True,surfaces=4,baseline=BASE/'static.json',
        scope_review='Existing K01 cockpit repairs on the unchanged R12 production executable.',root=root)
    for name,data in [('acceptance-plan.json',p),('capture-plan.json',[dict(state=k,height=h) for h,v in photograph_names(root,revision).items() for k in v])]:
        if (out/name).exists():acceptance.require(load(out/name)==data,'Frozen repair plan changed: '+name)
        else:write(out/name,data)
    lock=acceptance.freeze(out,1010,root)
    build=dict(version=1010,testOnly=False,hostRestored=True,normalExecutableSHA=HASH,acceptancePlanSHA256=lock['planSHA256'])
    verify_program(root,load(out/'static.json'),build);write(out/'plan.json',build)
    return p,lock


def finish(root,judgement,revision='r14'):
    if not judgement.strip():raise ValueError('Actual review required')
    out=root/OUT/('normal-'+revision)
    p,lock=freeze(root,revision);checks={};images=[]
    def bind(check,path,flag):
        checks[check]=dict(receipt=str(path),sha256=digest(path),assertions=['/'+flag])
    for h in VIEWS:
        receipt=camera_record(root,h,revision);path=out/f'client{h}.json'
        write(path,receipt);bind(f'affected-client-{h}',path,'helmActive')
        for n,sha in receipt['screenshots'].items():
            images.append(dict(state=Path(n).stem,height=h,path=str(Path(receipt['output'])/n),sha256=sha,sourceReceipt=str(path)))
        if h==1080:bind('normal-entry',path,'normalEntry')
    for name,path,body,flag in [('focused-native',out/'native.json',dict(sourceHashes=p['sourceHashes']),'geometryVerified'),
                                ('workflow-tests',out/'workflow.json',dict(inputHashes=p['inputs']),'allInputsVerified')]:
        write(path,dict(passed=True,**body,**{flag:True}));bind(name,path,flag)
    acceptance.require(set(checks)==set(p['requiredChecks']),'Repair acceptance checks diverged')
    visual=out/'visual-review.json';write(visual,dict(passed=True,sha256=HASH,images=images,judgement=judgement))
    write(out/'acceptance.json',dict(planSHA256=lock['planSHA256'],checks=checks,visualReview=str(visual)))
    write(out/'acceptance-verified.json',acceptance.verify(out,1010,root))
