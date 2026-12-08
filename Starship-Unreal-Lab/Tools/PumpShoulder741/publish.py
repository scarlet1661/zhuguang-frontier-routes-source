"""Promote the selected right-neck casting and its already-built ordinary client."""
import os
import shutil
import subprocess
import sys
from pathlib import Path

from review import E, LAB, OUT, PAK, POSES, read, sha, write
import release
from candidate_review import game, observe_stop_request
from Workflow import acceptance, plan


BASE = E/'IndustrialSample740/normal'
SELECTED = OUT/'neck-r2'
NORMAL = OUT/'normal'
PROGRAM = LAB/'Builds/Wayfarer-Playable-741/Windows'
BUILT = OUT/'build-shipping'
NAME = 'WayfarerRuntime/Private/WayfarerPump592.h'
HEADER = plan.SOURCE/NAME
MESH = 'Content/Wayfarer/Inspection592/Pump/Meshes/part_01700.uasset'


def reviewed():
    reopened = read(SELECTED/'reopen.json')
    visual = read(SELECTED/'comparison/review.json')
    assert reopened==read(SELECTED/'import.json')==visual['native']
    assert reopened['lodTriangles']==[3412,2104,298] and reopened['simpleCollisionShapes']==0
    assert read(SELECTED/'native-ready.json')['products']==plan.PUMP_741
    assert sha(SELECTED/'bundle/files.json')==plan.PUMP_BUNDLE_741
    files=read(SELECTED/'bundle/files.json')
    assert set(files)=={PAK+ext for ext in ('.pak','.utoc','.ucas')}
    assert all(sha(SELECTED/'bundle'/rel)==h for rel,h in files.items())
    assert all(sha(SELECTED/'native'/rel)==h for rel,h in plan.PUMP_741.items())
    compiled=read(BUILT/'build.json')
    assert compiled['baseContent']==740 and compiled['ordinarySources'] and compiled['hostRestored']
    assert sha(BUILT/compiled['binary'])==compiled['sha256']==read(OUT/'binding-check.json')['isolatedExecutable']
    assert all(r['client']==compiled['sha256'] for r in visual['captures'].values())
    return files,compiled


def adopt_project():
    old_header=read(BASE/'static.json')['sourceHashes'][NAME]
    prior={HEADER:old_header,Path(MESH):plan.PUMP_739[MESH]}
    files={Path(k):(SELECTED/'native'/k,v) for k,v in plan.PUMP_741.items()}
    files[HEADER]=(OUT/'isolated-source'/NAME,plan.PUMP_HEADER_741)
    backup=OUT/'rollback-editor-740'
    for rel,(src,target) in files.items():
        dest=LAB/rel
        old=prior.get(rel)
        existing=sha(dest) if dest.exists() else None
        assert existing in (old,target) and sha(src)==target,rel
        if old is not None:
            saved=backup/rel
            if not saved.exists():
                assert existing==old
                saved.parent.mkdir(parents=True,exist_ok=True)
                shutil.copy2(dest,saved)
            assert sha(saved)==old
    pending={}
    applied=[]
    try:
        for rel,(src,target) in files.items():
            dest=LAB/rel
            if dest.exists() and sha(dest)==target:
                continue
            dest.parent.mkdir(parents=True,exist_ok=True)
            tmp=dest.with_name(dest.name+'.stage741')
            assert not tmp.exists()
            pending[rel]=tmp
            shutil.copy2(src,tmp)
            assert sha(tmp)==target
        for rel,tmp in pending.items():
            dest=LAB/rel
            assert (sha(dest) if dest.exists() else None)==prior.get(rel)
            os.replace(tmp,dest)
            applied.append(rel)
    except BaseException:
        for rel in reversed(applied):
            dest=LAB/rel
            assert sha(dest)==files[rel][1]
            if rel in prior:
                shutil.copy2(backup/rel,pending[rel])
                os.replace(pending[rel],dest)
            else:
                dest.unlink()
        raise
    finally:
        for tmp in pending.values():
            tmp.unlink(missing_ok=True)
    write(backup/'paths.json',{rel.as_posix():prior.get(rel) for rel in files})


def stage():
    additions,compiled=reviewed()
    game.guard.idle(LAB)
    adopt_project()
    old=read(BASE/'static.json')
    assert old['version']==740 and old['passed'] and not old['testOnly']
    inputs=[LAB/HEADER,*[LAB/k for k in plan.PUMP_741],Path(__file__),Path(game.__file__),
            Path(plan.__file__),Path(release.__file__),Path(release.playable.__file__)]
    pins=read(BASE/'acceptance-plan.json')['options']['baseline_sources']
    scope=plan.create(inputs,task='MAIN741',publish=True,baseline=BASE/'static.json',baseline_sources=pins,
                      scope_review='Only the approved C-02 right-neck rendering mesh and its private finish. The pump binding accepts that finish for part_01700. Reuse the identical ordinary binary, the photographed cook and other MAIN740 files. Check the visible joint and the existing replacement action in the normal entry.')
    assert not scope['fullRegression'] and set(scope['sourceDelta'])=={HEADER.as_posix()}
    assert scope['sourceHashes']==compiled['sourceHashes']
    NORMAL.mkdir(exist_ok=True,parents=True)
    write(NORMAL/'acceptance-plan.json',scope)
    write(NORMAL/'capture-plan.json',[dict(height=h,state=Path(name).stem) for h in (720,1080) for name in POSES])
    lock=acceptance.freeze(NORMAL,741)
    sources={k:(Path(old['root'])/k,v) for k,v in old['hashes'].items()}
    guide='开始游玩.txt'
    note=sources[guide][0].read_bytes()
    assert note.count(b'MAIN740')==1
    expected=note.replace(b'MAIN740',b'MAIN741')
    if not (NORMAL/guide).exists():
        (NORMAL/guide).write_bytes(expected)
    assert (NORMAL/guide).read_bytes()==expected
    sources[guide]=(NORMAL/guide,sha(NORMAL/guide))
    sources[game.exe.as_posix()]=(BUILT/compiled['binary'],compiled['sha256'])
    for name,v in additions.items():
        k='WayfarerCandidate/Content/Paks/'+name
        assert k not in sources
        sources[k]=(SELECTED/'bundle'/name,v)
    for rel,(source,digest) in sources.items():
        dest=PROGRAM/rel
        assert dest.resolve().is_relative_to(PROGRAM.resolve()) and not {'playerdata','saved','userdir'}.intersection(x.lower() for x in Path(rel).parts)
        if not dest.exists():
            dest.parent.mkdir(parents=True,exist_ok=True)
            os.link(source,dest)
        assert sha(dest)==digest,rel
    assert {f.relative_to(PROGRAM).as_posix() for f in PROGRAM.rglob('*') if f.is_file()}==sources.keys()
    write(NORMAL/'static.json',dict(old,version=741,root=str(PROGRAM),exe=str(PROGRAM/game.exe),launcher=str(PROGRAM/'逐光.exe'),
          hashes={n:v for n,(_,v) in sources.items()},sourceHashes=compiled['sourceHashes']))
    write(NORMAL/'plan.json',dict(version=741,testOnly=False,hostRestored=True,normalExecutableSHA=compiled['sha256'],
          acceptancePlanSHA256=lock['planSHA256'],buildReceipt=str(BUILT/'build.json'),cookManifest=plan.PUMP_BUNDLE_741))
    print('MAIN741 staged from the approved ordinary executable and three container files.',flush=True)


def capture(h):
    folder=NORMAL/'shipping'/str(h)
    if not (folder/'captures.json').exists():
        game.capture('PumpCore737',base_version=741,base_content_only=True,folder=folder,height=h,
                     seed=SELECTED/'candidate'/str(h)/'crew-seed.json',fixed_step=True)


def verify():
    import numpy as np
    from PIL import Image
    scope=read(NORMAL/'acceptance-plan.json')
    additions,compiled=reviewed()
    visual=read(SELECTED/'comparison/review.json')
    images=[]
    for h in (720,1080):
        folder=NORMAL/'shipping'/str(h)
        selected=SELECTED/'candidate'/str(h)
        cap=read(folder/'captures.json')
        phase=read(folder/'phase-110.json')
        safety=read(folder/'client-safety.json')
        assert safety['exitCode']==safety['windows']==safety['endpoints']==0
        assert phase['actualPackagedClient'] and phase['passed'] and phase['presentationMetrics']['normalEntry']
        assert not any(phase[k] for k in ('personalSaveAccessed','nativeWindow','osInput'))
        assert cap['clientSha256']==compiled['sha256'] and not cap['testOnly']
        assert sha(folder/'crew-seed.json')==sha(selected/'crew-seed.json')
        assert cap['samples']==read(selected/'captures.json')['samples']
        passed={row['name'] for row in phase['checks'] if row['pass']}
        assert {'C02 production wheel and pipe gland are installed','C02 wheel turns 45 degrees and gland stays on the pipe',
                'retest restores circulation and repeated input cannot bill twice'}<=passed
        repaired=read(folder/'repaired.json')
        def installs(state):
            return [e for e in state['economy']['ledger'] if e.get('kind')=='pump_install']
        assert repaired['voyage']['resolved'] and installs(repaired)==installs(read(selected/'repaired.json'))
        assert len(installs(repaired))-len(installs(read(folder/'stocked.json')))==1
        record=NORMAL/f'client{h}.json'
        matches={}
        for name in POSES:
            path=folder/name
            row=visual['captures'][str(h)]['views'][name]
            prior,approved=map(Path,row['paths'])
            assert prior.is_file() and approved==selected/name and [sha(prior),sha(approved)]==row['sha256']
            assert sha(path)==cap['images'][name]
            rect=tuple(row['pipeRootRect'])
            roi=[]
            for picture in (prior,approved,path):
                with Image.open(picture) as im:
                    assert im.size==(h*16//9,h)
                    roi.append(np.asarray(im.convert('RGB').crop(rect),dtype='int16'))
            changed=np.abs(roi[0]-roi[1]).max(axis=2)>8
            assert changed.any()
            distances=[float(np.abs(roi[2]-ref)[changed].mean()) for ref in roi[:2]]
            assert distances[1]<distances[0] and distances[1]<2.,(name,distances)
            matches[name]=dict(approvedSHA=sha(approved),actualSHA=sha(path),samePNG=sha(approved)==sha(path),
                               meanAbsoluteRGBToOldAndApproved=distances)
            images.append(dict(height=h,state=Path(name).stem,path=str(path),sha256=sha(path),sourceReceipt=str(record)))
        write(record,dict(passed=True,normalEntry=True,sha256=compiled['sha256'],pid=None,output=str(folder),
              resolution=[h*16//9,h],testOnly=False,nativeWindows=0,osInput=False,personalSaveAccessed=False,
              coolingRestored=True,newInstallEntries=1,views=matches,phaseSHA=sha(folder/'phase-110.json')))
    tests=['test_acceptance.Routing.test_real_build_install_and_zip_call_gate_before_work','test_acceptance.ReleaseGate.test_old_client']
    test=subprocess.run([sys.executable,'-B','-m','unittest','-v',*tests],check=True,capture_output=True,
                        cwd=LAB/'Tools/Workflow',creationflags=subprocess.CREATE_NO_WINDOW)
    (NORMAL/'workflow-tests.log').write_bytes(test.stdout+test.stderr)
    write(NORMAL/'workflow.json',dict(passed=True,inputHashes=scope['inputs'],logSHA=sha(NORMAL/'workflow-tests.log')))
    write(NORMAL/'native.json',dict(passed=True,sourceHashes=scope['sourceHashes'],reopened=read(SELECTED/'reopen.json'),
          cooked=additions,buildSHA=sha(BUILT/'build.json')))
    write(NORMAL/'visual-review.json',dict(passed=True,sha256=compiled['sha256'],images=images,
          approvedComparison=str(SELECTED/'comparison/review.json')))
    routes={'workflow-tests':'workflow','focused-native':'native','normal-entry':'client720',
            'affected-client-720':'client720','affected-client-1080':'client1080'}
    checks={}
    for key in scope['requiredChecks']:
        path=NORMAL/(routes[key]+'.json')
        checks[key]=dict(receipt=str(path),sha256=sha(path),assertions=['/normalEntry' if key=='normal-entry' else '/passed'])
    write(NORMAL/'acceptance.json',dict(planSHA256=sha(NORMAL/'acceptance-plan.json'),checks=checks,visualReview=str(NORMAL/'visual-review.json')))
    write(NORMAL/'acceptance-verified.json',acceptance.verify(NORMAL,741))
    print('MAIN741 normal client accepted in both resolutions.',flush=True)


def install():
    acceptance.verify(NORMAL,741)
    old=read(BASE.parent/'desktop-installation.json')
    assert old['version']==740 and all(sha(Path(link['path']))==link['sha256'] for link in old['links'])
    assert all(sha(LAB/k)==v for k,v in plan.PUMP_741.items())
    game.guard.idle(LAB)
    if not (NORMAL/'installed.json').exists():
        subprocess.run([sys.executable,'-B',str(LAB/'Tools/Workflow/planned_release.py'),'install','--version','741',
                        '--evidence',str(NORMAL),'--previous-receipt',str(BASE/'installed.json')],check=True,creationflags=subprocess.CREATE_NO_WINDOW)
    done=read(NORMAL/'installed.json')
    assert done['version']==741 and done['installed'] and not done['personalSaveAccessed']
    assert all(sha(Path(done['target'])/k)==v for k,v in read(NORMAL/'static.json')['hashes'].items())
    assert all(sha(Path(done['rollback'])/k)==v for k,v in read(BASE/'static.json')['hashes'].items())
    assert all(sha(Path(link['path']))==link['sha256'] for link in old['links'])
    exe=Path(old['executable'])
    assert exe==Path(done['target'])/game.exe and sha(exe)==read(NORMAL/'plan.json')['normalExecutableSHA']
    write(OUT/'desktop-installation.json',dict(task='MAIN741',version=741,executable=str(exe),executableSha256=sha(exe),
          priorReceipt=str(BASE/'installed.json'),programReceipt=str(NORMAL/'installed.json'),rollback=done['rollback'],
          desktopChanged=True,personalSaveAccessed=False,shortcutRewritten=False,links=old['links'],meshCount=1,bundles=1,
          editorAssetRollback=str(OUT/'rollback-editor-740/paths.json')))
    subprocess.run([sys.executable,'-B',str(LAB/'Tools/Workflow/versions.py')],check=True,creationflags=subprocess.CREATE_NO_WINDOW)
    entries=read(E/'Workflow290/versions.json')['entries']
    assert all(any(e['role']==role and e['version']=='MAIN741' for e in entries) for role in ('桌面快捷方式','本机可玩版'))


if __name__=='__main__':
    for action in sys.argv[1:]:
        observe_stop_request()
        if action in ('720','1080'):
            capture(int(action))
        else:
            {'stage':stage,'verify':verify,'install':install}[action]()
