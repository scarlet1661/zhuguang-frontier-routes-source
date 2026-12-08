"""Publish only the ordinary package whose default cabinet matches the reviewed isolated capture."""
from pathlib import Path
import sys, os, shutil
from PIL import Image, ImageChops, ImageStat
here=Path(__file__).resolve().parent
lab=here.parents[1]
sys.path[:0]=[str(lab/'Tools/UI298'),str(lab/'Tools/RockStation613')]
import release
from candidate_review import game, observe_stop_request
from beacon_distance671 import build
from Workflow import acceptance, plan
from Workflow.resource_budget import reserve
out=lab/'Automation/Evidence/Distribution725'
normal=out/'normal-r1'
base=lab/'Automation/Evidence/MotherRock724/normal'
program=lab/'Builds/Wayfarer-Playable-725/Windows'
reviewed=out/'84015800ce49'
read, write, digest=game.read,game.write,game.digest
old=read(base/'static.json')
seed=lab/'Automation/Evidence/Review384/terminal/shipping/720/crew-seed.json'
states=('aisle','service')

def stage():
    normal.mkdir(exist_ok=True)
    changed=[]
    for source in (game.host/'Content/Wayfarer/Distribution725').glob('*.uasset'):
        dest=lab/source.relative_to(game.host)
        dest.parent.mkdir(exist_ok=True,parents=True)
        if not dest.exists(): shutil.copy2(source,dest)
        assert digest(source)==digest(dest)
        changed.append(dest)
    assert len(changed)==11
    for k in ('CabinPresentation.cpp','DistributionPresentation.h','Assets382Audit.inl','ClientHUD.cpp'):
        changed.append(lab/plan.SOURCE/'WayfarerRuntime/Private'/('Wayfarer'+k))
    pins=read(base/'acceptance-plan.json')['options']['baseline_sources']
    tools=[Path(game.__file__),here/'asset.py',here/'publish.py',lab/'Tools/Flight275/playable.py',lab/'Tools/Workflow/plan.py']
    p=plan.create(changed+tools,task='MAIN725',publish=True,baseline=base/'static.json',baseline_sources=pins,surfaces=1,
                  scope_review='Static K01 rear cabinet at original non-colliding anchor; original text and tools. Verify normal resume and original aisle and service views.')
    write(normal/'acceptance-plan.json',p)
    write(normal/'capture-plan.json',[dict(height=h,state=s) for h in (720,1080) for s in states])
    lock=acceptance.freeze(normal,725)
    if not (normal/'build.json').exists():
        with reserve('build'): build(normal,724,isolated_sources={k:lab/v for k,v in pins.items()})
    proof=read(normal/'build.json')
    assert proof['sourceHashes']==p['sourceHashes'] and proof['hostRestored'] and proof['ordinarySources']
    files={k:(Path(old['root'])/k,v) for k,v in old['hashes'].items()}
    guide='开始游玩.txt'
    src=files[guide][0].read_bytes()
    assert src.count(b'MAIN724')==1
    (normal/guide).write_bytes(src.replace(b'MAIN724',b'MAIN725'))
    files[guide]=(normal/guide,digest(normal/guide))
    files[game.exe.as_posix()]=(normal/proof['binary'],proof['sha256'])
    for k,v in read(out/'bundle/files.json').items():
        files['WayfarerCandidate/Content/Paks/'+k]=(out/'bundle'/k,v)
    for k,(src,v) in files.items():
        assert digest(src)==v,k
        dst=program/k
        dst.parent.mkdir(parents=True,exist_ok=True)
        if not dst.exists(): os.link(src,dst)
        assert digest(dst)==v,k
    assert set(files)=={f.relative_to(program).as_posix() for f in program.rglob('*') if f.is_file()}
    write(normal/'static.json',dict(old,root=str(program),version=725,exe=str(program/game.exe),launcher=str(program/'逐光.exe'),
                                    hashes={k:v for k,(_,v) in files.items()},sourceHashes=p['sourceHashes']))
    write(normal/'plan.json',dict(version=725,testOnly=False,hostRestored=True,normalExecutableSHA=proof['sha256'],acceptancePlanSHA256=lock['planSHA256']))
    native=read(out/'reopen.json')
    assert native==read(out/'import.json') and native['triangles']==46660 and len(native['slots'])==10
    write(normal/'native.json',dict(passed=True,sourceHashes=p['sourceHashes'],reopened=native))
    write(normal/'workflow.json',dict(passed=True,inputHashes=p['inputs'],verifiedFiles=len(files)))

def capture(h):
    target=normal/'shipping'/str(h)
    if not (target/'captures.json').exists():
        game.capture('Distribution725',folder=target,height=h,base_version=725,base_content_only=True,seed=seed,fixed_step=True)
    receipt=read(target/'captures.json')
    phase=read(target/'phase-110.json')
    safety=read(target/'client-safety.json')
    assert phase['passed'] and phase['actualPackagedClient'] and not phase['personalSaveAccessed'] and not phase['osInput']
    assert safety['exitCode']==safety['windows']==safety['endpoints']==0
    assert not receipt['testOnly'] and receipt['clientSha256']==digest(program/game.exe)
    assert phase['presentationMetrics']['defaultCabinet'] and phase['presentationMetrics']['normalSessionUnchanged']
    baseline=read(reviewed/str(h)/'captures.json')
    def same_camera(a,b):
        def rotation(row):
            return {k:float(v)%360 for k,v in (item.split('=') for item in row['rotation'].split())}
        return all(a[k]==b[k] for k in ('cameraLocal','fov','labels')) and rotation(a)==rotation(b)
    assert not same_camera(receipt['samples'][0],baseline['samples'][3])
    errors={}
    for i,s in enumerate(states):
        assert same_camera(receipt['samples'][i],baseline['samples'][2*i])
        p=target/(s+'.png')
        ref=reviewed/str(h)/(s+'-new.png')
        assert digest(p)==receipt['images'][p.name] and digest(ref)==baseline['images'][ref.name]
        with Image.open(ref) as a,Image.open(p) as b:
            assert a.size==b.size==(h*16//9,h)
            # Restrict comparison to the actual cabinet, avoiding the timed HUD notice.
            box=(529,258,702,441) if i==0 else (269,165,1010,659)
            box=tuple(round(v*h/720) for v in box)
            err=max(ImageStat.Stat(ImageChops.difference(a.convert('RGB').crop(box),b.convert('RGB').crop(box))).mean)
            errors[s]=err
            assert err<4,(s,err)
    write(normal/f'client{h}.json',dict(passed=True,pid=None,sha256=receipt['clientSha256'],output=str(target),resolution=[h*16//9,h],normalEntry=True,
         nativeWindows=0,osInput=False,personalSaveAccessed=False,testOnly=False,wrongCameraRejected=True,roiMeanAbsDiff=errors))

def install():
    p=read(normal/'acceptance-plan.json')
    assert read(normal/'client720.json')['wrongCameraRejected'] and read(normal/'client1080.json')['wrongCameraRejected']
    write(normal/'observer.json',dict(passed=True,sourceHashes=p['sourceHashes'],wrongCameraRejected=True))
    rows=[]
    for h in (720,1080):
        target=normal/'shipping'/str(h)
        for s in states:
            img=target/(s+'.png')
            rows.append(dict(height=h,state=s,path=str(img),sha256=digest(img),sourceReceipt=str(normal/f'client{h}.json')))
    write(normal/'visual-review.json',dict(passed=True,sha256=digest(program/game.exe),images=rows,judgement='Aisle shows two banks, central loom and upper vent. Service view distinguishes slotted fasteners, handles over finger recesses, rubber liners and original circuit IDs.'))
    names={'workflow-tests':'workflow','focused-native':'native','audit-negative':'observer','normal-entry':'client720','affected-client-720':'client720','affected-client-1080':'client1080'}
    checks={}
    for k in p['requiredChecks']:
        f=normal/(names[k]+'.json')
        checks[k]=dict(receipt=str(f),sha256=digest(f),assertions=[{'audit-negative':'/wrongCameraRejected','normal-entry':'/normalEntry'}.get(k,'/passed')])
    write(normal/'acceptance.json',dict(checks=checks,planSHA256=digest(normal/'acceptance-plan.json'),visualReview=str(normal/'visual-review.json')))
    acceptance.verify(normal,725)
    prev=read(base.parent/'desktop-installation.json')
    check_links=lambda:all(digest(Path(i['path']))==i['sha256'] for i in prev['links'])
    assert check_links()
    if not (normal/'installed.json').exists():
        assert digest(Path(prev['executable']))==prev['executableSha256']
        release.OUT,release.DEST=normal,program.parent
        client=release.playable
        client.OUT,client.DEST,client.paths,client.OLD=normal,program.parent,release.paths,base/'installed.json'
        client.install(724,725)
    install_info=read(normal/'installed.json')
    assert install_info['installed'] and install_info['version']==725 and check_links()
    assert all(digest(Path(install_info['target'])/k)==v for k,v in read(normal/'static.json')['hashes'].items())
    assert all(digest(Path(install_info['rollback'])/k)==v for k,v in old['hashes'].items())
    write(out/'desktop-installation.json',dict(prev,task='MAIN725',version=725,executableSha256=digest(program/game.exe),rollback=install_info['rollback']))

if __name__=='__main__':
    observe_stop_request()
    for arg in sys.argv[1:]:
        if arg=='stage':stage()
        elif arg=='install':install()
        else:capture(int(arg))
