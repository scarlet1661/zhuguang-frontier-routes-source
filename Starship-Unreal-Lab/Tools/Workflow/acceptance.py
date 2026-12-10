"""Check the scoped release plan and immutable evidence; never launches a client."""
import json
from importlib import import_module
import os
import struct
from pathlib import Path
try:
    from . import plan
    from .builds import LAB, digest, load, safe, write
except ImportError:
    import plan
    from builds import LAB, digest, load, safe, write

def require(value,message):
    if not value: raise ValueError(message)

def evidence(name,root=LAB):
    p=plan.project_path(name,root)
    require(p.is_relative_to(root/'Automation/Evidence'),'Evidence must be under Automation/Evidence')
    return p

def pointer(value,path):
    require(path.startswith('/'),'Use an explicit JSON pointer')
    for key in path[1:].split('/'):
        key=key.replace('~1','/').replace('~0','~')
        value=value[int(key)] if isinstance(value,list) else value[key]
    return value

def validate_plan(out,version,root=LAB):
    p=load(out/'acceptance-plan.json')
    require(p['task']==f'MAIN{version}' and p['release'] and not p['testOnly'],'Wrong release plan')
    now=plan.create(p['paths'],task=p['task'],publish=True,baseline=p['baseline']['path'],
        scope_review=p['scopeReview'],root=root,**p['options'])
    require(now==p,'Plan inputs, source, config, baseline or policy changed; replan affected work')
    captures=load(out/'capture-plan.json')
    require(isinstance(captures,list),'Capture plan must be a list')
    require(bool(captures),'A playable release needs a current representative in-game image')
    keys=[(r['height'],r['state']) for r in captures]
    require(len(keys)==len(set(keys)),'Duplicate planned capture')
    for h in (720,1080):
        count=sum(r['height']==h for r in captures)
        require(count<=p['captureBudget'][str(h)],'Too many planned screenshots; group equivalent states')
        if f'affected-client-{h}' in p['requiredChecks']: require(count>0,'Missing affected-view capture')
    require(all(r['height'] in (720,1080) and r['state'].strip() for r in captures),'Invalid capture')
    return p,captures

def freeze(out,version,root=LAB):
    """Before cooking; locks the scope and capture list without starting any tests."""
    p,captures=validate_plan(out,version,root)
    record=dict(version=version,planSHA256=digest(out/'acceptance-plan.json'),
        capturePlanSHA256=digest(out/'capture-plan.json'))
    target=out/'acceptance-lock.json'
    if target.exists(): require(load(target)==record,'Frozen build scope changed; use a new evidence directory')
    else: write(target,record)
    return record

def verify_build_binding(out, version, p, lock, build, static, root=LAB):
    if build.get('acceptancePlanSHA256') == lock['planSHA256']:
        return
    # A capture-only correction must not force a recook, but cannot relabel a
    # different source/config/resource build. Keep the original receipt intact.
    reuse=load(out/'build-reuse.json')
    prior=evidence(reuse['originalEvidence'],root)
    require(prior != out, 'Build reuse cannot refer to itself')
    names={'acceptance-plan.json','capture-plan.json','acceptance-lock.json','plan.json','static.json'}
    require(set(reuse['originalFiles'])==names,'Incomplete original build identity')
    for name,sha in reuse['originalFiles'].items():
        require(digest(prior/name)==sha,'Original build evidence changed: '+name)
    original=load(prior/'acceptance-plan.json')
    old_lock=load(prior/'acceptance-lock.json')
    require(old_lock==dict(version=version,planSHA256=digest(prior/'acceptance-plan.json'),
        capturePlanSHA256=digest(prior/'capture-plan.json')),'Original build scope is not frozen')
    require(build==load(prior/'plan.json') and static==load(prior/'static.json'), 'Build receipts were relabelled')
    require(build['version']==version and not build['testOnly'] and build['hostRestored'] and
        build['acceptancePlanSHA256']==old_lock['planSHA256'],'Original build incomplete or unbound')
    require(reuse['planSHA256']==lock['planSHA256'],'Reuse references another plan')
    require(load(out/'capture-plan.json')==load(prior/'capture-plan.json'),'Capture budget or states changed')
    require({k:v for k,v in p.items() if k!='inputs'}=={k:v for k,v in original.items() if k!='inputs'},
        'Capture correction changed sources, config, scope, baseline, or required checks')
    changed={k for k in set(p['inputs'])|set(original['inputs']) if p['inputs'].get(k)!=original['inputs'].get(k)}
    allowed={'Tools/Session370/capture.py','Tools/Sun431/capture.py','Tools/Outer429/capture.py'}
    # Exact reviewed capture-only change: compare the three camera coordinates numerically
    # so the observer's signed zero matches the packaged camera's unsigned zero.
    canopy_runner='Tools/Surface577/canopy_release657.py'
    if (version==657 and original['inputs'].get(canopy_runner)=='b08bd3279a7c58c88e5c25b3a3bc28fb74c24d3ef6411762476dca250685baaa'
            and p['inputs'].get(canopy_runner)=='6f2c551716f2c8487fa4eb08fb9e5a162a13caf952fb15e1bd2ce82323e9150a'):
        allowed.add(canopy_runner)
    cabinet_runner='Tools/Distribution725/publish.py'
    if (version==725 and original['inputs'].get(cabinet_runner)=='00eafec2ec52daf63ef86126944e18a8dd54888f9b13d128041b092232df0d58'
            and p['inputs'].get(cabinet_runner)=='221a3ff61ba9c995a1a4051e219c1ac0f322888cd8e6eb428493eae42d637c7e'):
        allowed.add(cabinet_runner)  # Same pose: +180 and -180 degrees are exactly one turn apart.
    require(bool(changed) and changed<=allowed and sorted(changed)==reuse['changedCaptureInputs'],
        'Only reviewed capture runners may reuse this build')
    require(static['sourceHashes']==p['sourceHashes'],'Reused build has old source')
    program=plan.project_path(static['root'],root)
    require(program.is_relative_to(root/'Builds'),'Reused program outside Builds')
    for name,sha in static['hashes'].items():
        require(digest(plan.project_path(program/name,root))==sha,'Reused program changed: '+name)

def verify(out,version,root=LAB):
    p,captures=validate_plan(out,version,root)
    lock=load(out/'acceptance-lock.json')
    require(lock==dict(version=version,planSHA256=digest(out/'acceptance-plan.json'),
        capturePlanSHA256=digest(out/'capture-plan.json')),'Build acceptance scope changed')
    static=load(out/'static.json'); build=load(out/'plan.json')
    if p['options'].get('baseline_runtime'):
        prior=load(plan.project_path(p['baseline']['path'],root))
        program=plan.project_path(static['root'],root)
        require(program.is_relative_to(root/'Builds') and program!=Path(prior['root']), 'Expected independent program')
        require(static['hashes'].keys()>=prior['hashes'].keys(),'Missing baseline program files')
        for name,expected in static['hashes'].items():
            require(digest(plan.project_path(program/name,root))==expected,'Program file changed: '+name)
            if name in prior['hashes'] and name!='开始游玩.txt':
                require(prior['hashes'][name]==expected,'Content release replaced a baseline file: '+name)
        extras=static['hashes'].keys()-prior['hashes'].keys()
        prefix={711:'Berth711_P',726:'zzCabinetType726_12_P',727:'zzCircuit16_13_P',728:'zzServiceSillR3_15_P',730:'zzK01Frames730_16_P',731:'zzServiceHeader731_17_P',738:'zzPumpCore738_25_P'}.get(version)
        if version==742:
            require({n:static['hashes'][n] for n in extras}==plan.flange_bundle_742(root),
                    'C-02 release differs from the two photographed B2 containers')
        elif version==748:
            require({n:static['hashes'][n] for n in extras}==plan.exterior_bundle_748(root),
                    'Exterior release differs from the final three-surface Shipping comparison')
        elif version==752:
            require({n:static['hashes'][n] for n in extras}==plan.cowl_bundle_752(root),
                    'Nose cowl differs from the player-approved satin Shipping comparison')
        elif version==755:
            require({n:static['hashes'][n] for n in extras}==plan.curtain_bundle_755(root),
                    'Bunk curtain differs from the approved upper-fall Shipping comparison')
        elif version==760:
            require({n:static['hashes'][n] for n in extras}==plan.cabin_lockers_bundle_760(root),
                    'Cabinet install differs from the photographed all-cabin bundle')
        elif version==786:
            require({n:static['hashes'][n] for n in extras}=={n:h for n,(_,h) in plan.bedding_art_786(root)[1].items()},
                    'Bedding install differs from the reviewed pillow, blanket and mattress packages')
        elif version in (808,809,822,826):
            module = {808:'berth808',809:'galley809',822:'duty_tablet822',826:'breakfast826'}[version]
            release = import_module(f'{__package__}.{module}' if __package__ else module)
            reviewed = {name: sha for name, (_,sha) in release.release_files(root).items()}
            require(reviewed and {name: static['hashes'][name] for name in extras} == reviewed,
                    'Installed cabin assets must match the reviewed package selection')
        elif version==758:
            require({n:static['hashes'][n] for n in extras}==plan.pilot_seat_bundle_758(root),
                    'The K-01 pilot seat differs from the final B2 Shipping comparison')
        else:
            require(prefix and extras=={'WayfarerCandidate/Content/Paks/'+prefix+s for s in ('.pak','.utoc','.ucas')},'Unreviewed content patch')
        if version==728:
            bundle=root/'Automation/Evidence/ServiceSillR3/bundle/files.json'
            require(digest(bundle)=='08d3ee933d14c5733a037b02e5401a683ad2816ec47043e3fbfb5aa732f97f3a','Unapproved sill bundle')
            require({Path(n).name:static['hashes'][n] for n in extras}==load(bundle),'Sill differs from captured content')
        if version==730:
            bundle=root/'Automation/Evidence/K01Frames730/bundle/files.json'
            require(digest(bundle)=='c9c181c31bf76d457dd14327d031235fdb31dc6e8bc3b96d13288544b5de3f5a' and
                    {Path(n).name:static['hashes'][n] for n in extras}==load(bundle),'E2 differs from the four inspected meshes')
        if version==731:
            bundle=root/'Automation/Evidence/ServiceHeader731/bundle/files.json'
            require(digest(bundle)==plan.HEADER_BUNDLE_731 and {Path(n).name:static['hashes'][n] for n in extras}==load(bundle),
                    'Maintenance header differs from the single inspected mesh')
        if version==738:
            bundle=root/'Automation/Evidence/PumpCore738r3/bundle/files.json'
            require(digest(bundle)==plan.PUMP_BUNDLE_738 and {Path(n).name:static['hashes'][n] for n in extras}==load(bundle),
                    'C-02 differs from the inspected cartridge and saddle')
    require(static['version']==version and static['sourceHashes']==p['sourceHashes'],'Wrong build sources')
    require(build['version']==version and build['hostRestored'] and build['testOnly'] is False,'Not a completed normal build')
    verify_build_binding(out,version,p,lock,build,static,root)
    exe=plan.project_path(static['exe'],root)
    require(exe.is_relative_to(root/'Builds'),'Not a project program')
    exe_hash=digest(exe)
    require(exe_hash==build['normalExecutableSHA'],'Client identity changed')
    if version==1008:
        helm=import_module(f'{__package__}.helm1008' if __package__ else 'helm1008')
        helm.verify_program(root,static,build)
    if version==1009:
        merged=import_module(f'{__package__}.integrated1009' if __package__ else 'integrated1009')
        merged.verify_program(root,static,build)
    if version==1010:
        cockpit=import_module(f'{__package__}.cockpit1010' if __package__ else 'cockpit1010')
        cockpit.verify_program(root,static,build)
    if version in (1011,1012):
        policy='cockpit1011_final' if out.name in ('normal-r19','normal-r20','normal-r21','normal-r22') else 'cockpit1011'
        cockpit=import_module(f'{__package__}.{policy}' if __package__ else policy)
        cockpit.verify_program(root,static,build)
    if version==1025:
        cockpit=import_module(f'{__package__}.cockpit1025' if __package__ else 'cockpit1025')
        cockpit.verify_program(root,static,build)
    if version==1000:
        art=import_module(f'{__package__}.exterior1000' if __package__ else 'exterior1000')
        base=load(root/art.BASE/'static.json')['hashes']
        directory=root/art.OUT/'ordinary-combined'
        compiled=load(directory/'build.json')
        rel=exe.relative_to(Path(static['root']))
        changed={n for n in base if static['hashes'].get(n)!=base[n]}
        extras={n:h for n,h in static['hashes'].items() if n not in base}
        require(compiled['hostRestored'] and compiled['sourceHashes']==static['sourceHashes'] and
                compiled['sha256']==exe_hash and static['hashes'][rel.with_suffix('.pdb').as_posix()]==digest(directory/rel.with_suffix('.pdb').name)
                and changed=={rel.as_posix(),rel.with_suffix('.pdb').as_posix(),'开始游玩.txt'}
                and extras=={n:h for n,(_,h) in art.release_files(root).items()},
                'MAIN1000 staged executable, symbols or mounted release selection differs')
    if version==821:
        art=import_module(f'{__package__}.k01_backlog821' if __package__ else 'k01_backlog821')
        base=load(plan.project_path(p['baseline']['path'],root))
        inherited=base['hashes']
        changed={n for n in inherited if static['hashes'].get(n)!=inherited[n]}
        extras={n:h for n,h in static['hashes'].items() if n not in inherited}
        require(exe_hash==art.EXE and changed=={exe.relative_to(Path(static['root'])).as_posix(),'开始游玩.txt'}
                and extras=={n:h for n,(_,h) in art.release_files(root).items()},
                'MAIN821 must retain the complete MAIN820 program with only the reviewed art and normal binary added')
    if version==729:
        prior=load(plan.project_path(p['baseline']['path'],root))
        exe_rel=exe.relative_to(Path(static['root'])).as_posix()
        require(exe_hash=='9a3e89a6965afe772955dfeb9b7672db120e6b318b0871a2806b6128448f93e0'
                and set(static['hashes'])==set(prior['hashes'])
                and {k for k,v in static['hashes'].items() if prior['hashes'][k]!=v}=={exe_rel,'开始游玩.txt'},
                'Expected reviewed dispatch executable and intact MAIN728 contents')
    a=load(out/'acceptance.json')
    require(a['planSHA256']==lock['planSHA256'],'Acceptance references a different plan')
    require(set(a['checks'])==set(p['requiredChecks']),'Missing checks or unnecessary checks added to the release gate')
    clients={}; receipts={}
    for name,kind in p['requiredChecks'].items():
        item=a['checks'][name]; path=evidence(item['receipt'],root)
        require(digest(path)==item['sha256'],'Receipt changed: '+name)
        r=load(path); receipts[str(path)]=item['sha256']
        require(r.get('passed') is True,'Incomplete or failed receipt: '+name)
        require(item.get('assertions'),'Name the relevant native assertions: '+name)
        require(all(pointer(r,key) is True for key in item['assertions']),'Required native assertion failed: '+name)
        if kind=='client':
            require(r.get('sha256')==exe_hash and 'pid' in r and r['pid'] is None,'Old client or running/incomplete result: '+name)
            require(r.get('personalSaveAccessed') is False and r.get('osInput') is False and r.get('nativeWindows')==0,'Unsafe or unspecified client run: '+name)
            require(not r.get('testOnly',False),'QA executable receipt cannot publish a normal client')
            if name.startswith('affected-client-'):
                require(r.get('resolution',[0,0])[1]==int(name.rsplit('-',1)[1]),'Wrong resolution: '+name)
                if version==1008:
                    helm.verify_camera_run(root,r,r['resolution'][1])
                if version==1009:
                    merged.verify_camera(root,r,r['resolution'][1])
                if version==1010:
                    revision=out.name.removeprefix('normal-')
                    require(revision in ('r14','r15','r16','r17'),'Unknown cockpit repair revision')
                    require(r==cockpit.camera_record(root,r['resolution'][1],revision),'Cockpit inspection changed')
                if version in (1011,1012):
                    require(r==cockpit.camera_record(root,r['resolution'][1]),'R18 Shipping cockpit photographs changed')
                if version==1025:
                    require(r==cockpit.camera_record(root,r['resolution'][1]),'R34 Shipping cockpit photographs changed')
            if version==728 and name=='normal-entry':
                require(path==root/'Automation/Evidence/Circuit16/normal/client720.json','Expected accepted MAIN727 entry')
            elif version in (822,826) and name=='normal-entry':
                entry=root/'Automation/Evidence/VesselSwitch821/normal/client720.json'
                previous=plan.project_path(p['baseline']['path'],root).parent
                require(path==entry and r['normalEntry'] and
                        load(previous/'acceptance-verified.json')['receipts'][str(path)]==item['sha256'],
                        'Expected the verified ordinary MAIN821 entry on the identical executable')
            elif version in (808,809) and name=='normal-entry':
                entry = root/'Automation/Evidence/K01Bedding786/normal/client720.json'
                previous = root/'Automation/Evidence'/('K01Bedding786' if version==808 else 'K01Berth808')/'normal'
                require(path == entry and r.get('normalEntry') is True
                        and load(previous/'acceptance-verified.json')['receipts'][str(path)] == item['sha256'],
                        'Expected already accepted MAIN786 ordinary entry on the unchanged executable')
            else:
                clients[str(path)]=r
        elif kind in ('integrated-entry','integrated-freight'):
            require(version==1009, 'Unexpected integrated session receipt')
            merged.verify_session(root,name,path)
        elif kind in ('berth-wall-observer','galley-observer','dining-observer','tablet-observer','breakfast-observer'):
            expected_version, module, selection = {
                'berth-wall-observer': (808, 'berth808_evidence', plan.BERTH_SELECTION_808),
                'galley-observer': (809, 'galley809_evidence', plan.GALLEY_SELECTION_809),
                'dining-observer': (820, 'dining820_evidence', plan.DINING_SELECTION_820),
                'tablet-observer': (822, 'duty_tablet822', plan.TABLET_SELECTION_822),
                'breakfast-observer': (826, 'breakfast826', plan.BREAKFAST_SELECTION_826),
            }[kind]
            require(version == expected_version and name in ('affected-client-720','affected-client-1080'),
                    'Unexpected cabin observer scope')
            height = int(name.rsplit('-',1)[1])
            proof = import_module(f'{__package__}.{module}' if __package__ else module)
            folder, frames = proof.capture(root, height)
            require(r.get('testOnly') is True and r['height'] == height and evidence(r['output'],root) == folder
                    and frames['clientSha256'] == r['observerSHA256']
                    and digest(folder/'captures.json') == r['captureSHA256']
                    and r['selectionSHA256'] == p['inputs'][selection],
                    'Cabin observer receipt differs from the photographed selection')
            clients[str(path)] = r
        elif kind=='cabin-fronts-observer':
            require(version==760 and name in ('affected-client-720','affected-client-1080') and
                    p['requiredChecks'].get('normal-entry')=='client','Expected a separate ordinary client run')
            height=int(name.rsplit('-',1)[1])
            art=root/'Automation/Evidence/K01CabinLockers760'
            folder=art/'shipping/after'/str(height)
            capture=load(folder/'captures.json')
            review=art/'review.json'
            require(r.get('testOnly') is True and r['height']==height and evidence(r['output'],root)==folder
                    and digest(review)==r['reviewSHA256']=='e1d3676a849fff01da053a313cddae6c66da9e4e8d1522cf0924ddeb94d1b629'
                    and digest(folder/'captures.json')==r['captureSHA256'],'Cabin-front review or photographs changed')
            require(capture.get('testOnly') is True and capture['clientSha256']==r['observerSHA256']==load(review)['observerSHA256']
                    and capture['images']==load(review)['captures'][str(height)]['after'],'Unexpected cabinet observer')
            clients[str(path)]=r
        elif kind=='pilot-seat-observer':
            require(version==758 and name in ('affected-client-720','affected-client-1080')
                    and p['requiredChecks'].get('normal-entry')=='client','Expected a separate ordinary K-01 client run')
            height=int(name.rsplit('-',1)[1])
            art=root/'Automation/Evidence/K01PilotSeatStudy/open-frame-b2/shoulder-fit'
            review=art/'review.json'
            folder=art/'shipping/after'/str(height)
            require(r.get('testOnly') is True and r.get('passed') and r.get('seated') and r.get('height')==height
                    and Path(r['output'])==folder and r['reviewSHA256']==digest(review)
                    and r['reviewSHA256']=='c9c8695fbb9eece24c9866e2b5d2017370fd7f74c19afc276919a93d0a4d4ffe'
                    and r['captureSHA256']==digest(folder/'captures.json'),'B2 seat capture identity changed')
            photographed=load(folder/'captures.json')
            require(photographed.get('testOnly') is True and photographed['clientSha256']==r['observerSHA256']==load(review)['observerSHA256']
                    and photographed['images']==load(review)['captures'][str(height)]['after'],'Expected the photographed B2 seat revision')
            clients[str(path)]=r
        elif kind=='curtain-observer':
            require(version==755 and name in ('affected-client-720','affected-client-1080') and
                    p['requiredChecks'].get('normal-entry')=='client','Expected a separate ordinary K-01 client run')
            height=int(name.rsplit('-',1)[1])
            art=root/'Automation/Evidence/K01BunkCurtainStudy/strap-a/upper-fall'
            folder=art/'shipping/after'/str(height)
            capture=folder/'captures.json'
            pin={720:'c34d64c9cdf0f1e67703ef78ea86ac8b936fda9f358640b39659e881de6e75a5',
                 1080:'e89710f2a7616eafab16827dd1713934c5bde3cc870b7dbccdd58728b1ec59ff'}[height]
            require(r['testOnly'] and r['height']==height and evidence(r['output'],root)==folder and
                    digest(capture)==pin==r['captureSHA256'],'Unrecognized bunk curtain observer output')
            model=art/'review/receipt.json'
            require(digest(model)==r['modelReviewSHA256']=='96a773711ae776e80bbf0f6970a5a4e441143ae7cdcbfdab972d0f93371a65fb',
                    'Wrong selected curtain model and material review')
            cap=load(capture)
            require(cap['testOnly'] and cap['clientSha256']==r['observerSHA256']==load(model)['observerSHA256'] and
                    set(cap['images'])=={'aisle.png','bedside.png'} and
                    all(digest(folder/n)==sha for n,sha in cap['images'].items()),'Selected curtain photographs changed')
            clients[str(path)]=r
        elif kind=='sill-observer':
            folder=root/'Automation/Evidence/ServiceSillR3/after'
            cap=load(folder/'captures.json')
            require(version in (728,729) and name=='affected-client-720' and
                    digest(folder/'captures.json')=='26552a8cccaf1343af6c7acdb9276390ab1dbbdfdf15871ffa6f3add48b5a662','Wrong approved views')
            require(evidence(r['output'],root)==folder and r['testOnly'] and cap['testOnly'] and
                    r['observerSHA256']==cap['clientSha256'],'Expected isolated Shipping observer')
            require(all(digest(folder/n)==h for n,h in cap['images'].items()),'Captured image changed')
            clients[str(path)]=r
        elif name=='workflow-tests':
            require(r.get('inputHashes')==p['inputs'],'Stale workflow tests')
        else: require(r.get('sourceHashes')==p['sourceHashes'],'Stale CPU/native evidence: '+name)
    review_path=evidence(a['visualReview'],root); review=load(review_path)
    require(review.get('passed') is True and review.get('sha256')==exe_hash,'Missing current visual review')
    images=review.get('images',[])
    require({(r['height'],r['state']) for r in images}=={(r['height'],r['state']) for r in captures}
        and len(images)==len(captures),'Visual review differs from planned captures')
    reviewed=set()
    for row in images:
        img=evidence(row['path'],root); receipt=evidence(row['sourceReceipt'],root)
        require(str(receipt) in clients,'Image has no checked client receipt')
        r=clients[str(receipt)]; output=evidence(r['output'],root)
        require(img.is_relative_to(output),'Image is outside the client output')
        require(digest(img)==row['sha256'],'Image changed')
        reviewed.add(img)
        with img.open('rb') as f: header=f.read(24)
        require(header[:8]==b'\x89PNG\r\n\x1a\n' and struct.unpack('>II',header[16:24])==
            ({720:1280,1080:1920}[row['height']],row['height']),'Image dimensions do not match')
    # Budget actual emitted originals, not just a small review subset of a large capture run.
    emitted=set()
    for output in {evidence(r['output'],root) for r in clients.values()}:
        require(output.is_dir(),'Missing client output')
        for directory,dirs,files in os.walk(output,followlinks=False):
            for name in dirs: safe(Path(directory)/name,root)
            for name in files:
                if name.lower().endswith('.png'): emitted.add(safe(Path(directory)/name,root))
    require(emitted==reviewed,'Unplanned/unreviewed captures: fix the capture script, do not just discard images')
    # One run may satisfy multiple checks; don't start another just for a new receipt name.
    return dict(passed=True,version=version,policy=plan.POLICY,exeSHA256=exe_hash,
        planSHA256=lock['planSHA256'],receipts=receipts,visualReviewSHA256=digest(review_path),
        uniqueReceipts=len(receipts),requiredChecks=list(p['requiredChecks']),captures=len(images),
        personalSaveAccessed=False)
