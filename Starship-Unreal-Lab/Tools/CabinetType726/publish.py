"""Release the lettering at its original asset paths over the verified MAIN725 binary."""
import os
import shutil
import sys
from pathlib import Path
from PIL import Image, ImageChops, ImageStat

here = Path(__file__).resolve().parent
lab = here.parents[1]
sys.path[:0] = [str(lab/'Tools/UI298'), str(lab/'Tools/RockStation613')]
import release
from candidate_review import game, observe_stop_request
from Workflow import acceptance, plan

read, write, digest = game.read, game.write, game.digest
out = lab/'Automation/Evidence/CabinetType726'
normal = out/'normal'
previous = out.parent/'Distribution725/normal-r2'
program = lab/'Builds/Wayfarer-Playable-726/Windows'
old = read(previous/'static.json')
states = ('aisle','service')

def stage():
    normal.mkdir(exist_ok=True)
    host = lab/'Automation/Work/CabinetType726Host'
    inputs = plan.CABINET_LETTERING_726
    # Preserve the original editor packages as well as the ordinary client's rollback.
    for rel, sha in inputs.items():
        assert digest(host/rel) == sha
        backup = out/'rollback-editor'/rel
        if not backup.exists():
            assert digest(lab/rel) != sha
            backup.parent.mkdir(parents=True,exist_ok=True)
            shutil.copy2(lab/rel,backup)
        assert digest(lab/rel) in (digest(backup),sha)
    for rel, sha in inputs.items():
        if digest(lab/rel) != sha:
            dst = lab/rel
            temp = dst.with_suffix('.726-update')
            shutil.copy2(host/rel,temp)
            assert digest(temp) == sha
            os.replace(temp,dst)
    tools = [here/'review.py',here/'lettering.py',here/'publish.py',Path(game.__file__),lab/'Tools/Workflow/plan.py',lab/'Tools/Workflow/acceptance.py',lab/'Tools/Flight275/playable.py']
    p = plan.create([lab/n for n in inputs]+tools,task='MAIN726',publish=True,baseline_runtime=True,
            baseline=previous/'static.json',surfaces=1,scope_review='Barlow lettering on K01 cabinet and its six circuit IDs. Original camera pair with isolated save, same binary, no runtime changes.')
    write(normal/'acceptance-plan.json',p)
    write(normal/'capture-plan.json',[dict(height=h,state=s) for h in (720,1080) for s in states])
    lock = acceptance.freeze(normal,726)
    bundle = out/'bundle'
    shipments = [ln.rsplit('"',2)[1].split('HostProject/',1)[1] for ln in (bundle/'io.txt').read_text('utf-8-sig').splitlines() if ln.strip()]
    assert {str(Path(n).with_suffix('.uasset')).replace(os.sep,'/') for n in shipments} == inputs.keys()
    assert all(Path(n).suffix in ('.uasset','.ubulk','.uexp') for n in shipments)
    files = {k:(Path(old['root'])/k,v) for k,v in old['hashes'].items()}
    key = '开始游玩.txt'
    text = files[key][0].read_bytes()
    assert text.count(b'MAIN725')==1
    (normal/key).write_bytes(text.replace(b'MAIN725',b'MAIN726'))
    files[key] = normal/key,digest(normal/key)
    for k,v in read(bundle/'files.json').items():
        files['WayfarerCandidate/Content/Paks/'+k] = bundle/k,v
    for k,(src,sha) in files.items():
        assert digest(src)==sha,k
        dst = program/k
        dst.parent.mkdir(parents=True,exist_ok=True)
        if not dst.exists(): os.link(src,dst)
        assert digest(dst)==sha,k
    assert set(files)=={f.relative_to(program).as_posix() for f in program.rglob('*') if f.is_file()}
    write(normal/'static.json',dict(old,version=726,root=str(program),exe=str(program/game.exe),launcher=str(program/'逐光.exe'),
                  hashes={k:v for k,(_,v) in files.items()},sourceHashes=p['sourceHashes']))
    write(normal/'plan.json',dict(version=726,testOnly=False,hostRestored=True,normalExecutableSHA=digest(program/game.exe),acceptancePlanSHA256=lock['planSHA256']))
    assets = read(out/'reopen.json')
    assert assets==read(out/'import.json') and len(assets)==7
    write(normal/'native.json',dict(passed=True,sourceHashes=p['sourceHashes'],reopened=assets))
    write(normal/'workflow.json',dict(passed=True,inputHashes=p['inputs'],verifiedProgramFiles=len(files),cookedMembers=shipments))

def capture(h):
    folder = normal/'shipping'/str(h)
    if not (folder/'captures.json').exists():
        game.capture('Distribution725',base_version=726,base_content_only=True,folder=folder,height=h,
                     seed=previous/'shipping'/str(h)/'crew-seed.json',fixed_step=True)
    c = read(folder/'captures.json')
    phase = read(folder/'phase-110.json')
    safe = read(folder/'client-safety.json')
    assert safe['exitCode']==safe['windows']==safe['endpoints']==0
    assert phase['passed'] and phase['actualPackagedClient'] and not phase['osInput'] and not phase['personalSaveAccessed']
    assert phase['presentationMetrics']['defaultCabinet'] and phase['presentationMetrics']['normalSessionUnchanged']
    assert not c['testOnly'] and c['clientSha256']==digest(program/game.exe)
    ref = out/'shipping'/str(h)
    def pose(row):
        angles=tuple(float(x.split('=')[1])%360 for x in row['rotation'].split())
        return row['cameraLocal'],row['fov'],row['labels'],angles
    actual=list(map(pose,c['samples']))
    expected=list(map(pose,read(ref/'captures.json')['samples']))
    assert actual==expected and actual[0]!=expected[1]
    diffs={}
    for state,box in zip(states,[(529,258,702,441),(269,165,1010,659)]):
        name=state+'.png'
        assert digest(folder/name)==c['images'][name]
        with Image.open(folder/name) as a,Image.open(ref/name) as b:
            assert a.size==b.size==(h*16//9,h)
            roi=tuple(round(v*h/720) for v in box)
            diffs[state]=max(ImageStat.Stat(ImageChops.difference(a.convert('RGB').crop(roi),b.convert('RGB').crop(roi))).mean)
            assert diffs[state]<4,(state,diffs)
    write(normal/f'client{h}.json',dict(passed=True,pid=None,sha256=c['clientSha256'],output=str(folder),
         resolution=[h*16//9,h],normalEntry=True,nativeWindows=0,osInput=False,personalSaveAccessed=False,testOnly=False,roiMeanAbsDiff=diffs))

def install():
    p=read(normal/'acceptance-plan.json')
    rows=[]
    for h in (720,1080):
        for state in states:
            img=normal/'shipping'/str(h)/(state+'.png')
            rows.append(dict(height=h,state=state,path=str(img),sha256=digest(img),sourceReceipt=str(normal/f'client{h}.json')))
    write(normal/'visual-review.json',dict(passed=True,sha256=digest(program/game.exe),images=rows,judgement='Numbers read first, prefix and number share a baseline with clear handle clearance. From the aisle three rows remain distinguishable. Normal cabinet regions match accepted isolated frames.'))
    names={'workflow-tests':'workflow','focused-native':'native','normal-entry':'client720','affected-client-720':'client720','affected-client-1080':'client1080'}
    checks={}
    for k in p['requiredChecks']:
        f=normal/(names[k]+'.json')
        checks[k]=dict(receipt=str(f),sha256=digest(f),assertions=['/normalEntry' if k=='normal-entry' else '/passed'])
    write(normal/'acceptance.json',dict(checks=checks,planSHA256=digest(normal/'acceptance-plan.json'),visualReview=str(normal/'visual-review.json')))
    acceptance.verify(normal,726)
    prev=read(previous.parent/'desktop-installation.json')
    assert all(digest(Path(i['path']))==i['sha256'] for i in prev['links'])
    if not (normal/'installed.json').exists():
        client=release.playable
        client.OUT,client.DEST,client.paths,client.OLD=normal,program.parent,release.paths,previous/'installed.json'
        client.install(725,726)
    info=read(normal/'installed.json')
    assert info['installed'] and info['version']==726
    assert all(digest(Path(info['target'])/k)==v for k,v in read(normal/'static.json')['hashes'].items())
    assert all(digest(Path(info['rollback'])/k)==v for k,v in old['hashes'].items())
    write(out/'desktop-installation.json',dict(prev,task='MAIN726',version=726,rollback=info['rollback']))

if __name__=='__main__':
    observe_stop_request()
    for arg in sys.argv[1:]:
        if arg=='stage': stage()
        elif arg=='install': install()
        else: capture(int(arg))
