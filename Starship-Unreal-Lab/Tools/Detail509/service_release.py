"""Release the inspected C03 A cabinet and the opt-in observer from the same Shipping build."""
import json
import os
from pathlib import Path
import shutil
import sys

import service_capture as capture
from service_capture import game, lab, release
from Workflow import acceptance, plan

read, write, sha = game.read, game.write, game.digest
ev = lab/'Automation/Evidence'
previous = ev/'DeskHint720/normal'
out = ev/'CoolingService721'
normal = out/'normal'
dest = lab/'Builds/Wayfarer-Playable-721'
root = dest/'Windows'
trial = ev/'Detail509/cooling-a-service'
manifest = '0f1e4d8040069e4f62eede3b3e96207e97a87235d630c660e47616a7f3129d1c'
private = trial/'private'/manifest
bundle = private/'bundle'
audit = 'WayfarerRuntime/Private/WayfarerDetail510Audit.inl'
build = trial/sha(lab/plan.SOURCE/audit)[:16]/'build'
b = read(build/'build.json')


def retain(path, src):
    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.exists():
        with path.open('xb') as target, src.open('rb') as source:
            shutil.copyfileobj(source,target)
    assert sha(path)==sha(src), path


def prepare():
    normal.mkdir(exist_ok=True,parents=True)
    mesh = read(private/'reopen.json')['asset']
    directory = Path(mesh.removeprefix('/Game/')).parents[1]
    host = game.host/'Content'
    assets = sorted((host/directory).rglob('*.uasset'))
    assert len(assets)==5
    for src in assets:
        retain(lab/'Content'/src.relative_to(host),src)
    binding = lab/'Content/Vessels/C03/bindings.json'
    raw = binding.read_bytes()
    if sha(binding)=='e44cdac6fc79f339889a1902f17bb627255c9d26522362b4784216851c533941':
        old = b'/Game/Wayfarer/Inspection509/C03ColdChain/Meshes/SM_C03_Cooling_A.'
        assert raw.count(old)==1
        data = raw.replace(old,(mesh+'.').encode())
        assert json.loads(data)==read(bundle/'assembly.json')
        temp=binding.with_suffix('.main721.tmp')
        with temp.open('xb') as f: f.write(data)
        try:
            assert binding.read_bytes()==raw
            os.replace(temp,binding)
        finally:
            temp.unlink(missing_ok=True)
    assert sha(binding)=='0e9cd177c089783677882674705795ac86802fcd48ec31a32a14e51a3ef315b0'
    pins=read(previous/'acceptance-plan.json')['options']['baseline_sources'].copy()
    baseline=read(previous/'static.json')
    for filename, path in [('WayfarerOuterArt.cpp','BinFold715/source'),
                           ('WayfarerCavern613Audit.inl','Notch713/rock-group/isolated/uv3/source')]:
        key='WayfarerRuntime/Private/'+filename
        src=ev/path/filename
        assert sha(src)==baseline['sourceHashes'][key]
        copied=out/'baseline-sources'/key
        retain(copied,src)
        pins[key]=copied.relative_to(lab).as_posix()
    paths=[lab/'Content'/src.relative_to(host) for src in assets]
    paths += [binding,lab/plan.SOURCE/audit,Path(__file__),Path(capture.__file__),
              lab/'Tools/Detail509/service_review.py',lab/'Tools/Detail509/import_service_assets.py',
              lab/'Tools/Detail509/cooling_a_service.py',Path(game.__file__),Path(plan.__file__),Path(release.playable.__file__)]
    p=plan.create(paths,task='MAIN721',publish=True,baseline=previous/'static.json',baseline_sources=pins,
                  scope_review='One non-colliding cabinet display, private material and three maps. Two original game views. No gameplay source changes.')
    assert p['sourceHashes']==b['sourceHashes'] and b['hostRestored']
    for name, obj in [('acceptance-plan.json',p),('capture-plan.json',[dict(height=h,state=v) for h in (720,1080) for v in ('aisle','service')])]:
        path=normal/name
        if path.exists(): assert read(path)==obj,path
        else: write(path,obj)
    lock=acceptance.freeze(normal,721)
    files={n:(Path(baseline['root'])/n,d) for n,d in baseline['hashes'].items()}
    guide='开始游玩.txt'
    old=files[guide][0].read_bytes()
    assert old.count(b'MAIN720')==1
    (normal/guide).write_bytes(old.replace(b'MAIN720',b'MAIN721'))
    files[guide]=(normal/guide,sha(normal/guide))
    files[game.exe.as_posix()]=(build/b['binary'],b['sha256'])
    for n,d in read(bundle/'files.json').items():
        key='WayfarerCandidate/Content/Paks/'+n
        assert key not in files
        files[key]=(bundle/n,d)
    for n,(src,d) in files.items():
        assert sha(src)==d,n
        target=root/n
        target.parent.mkdir(exist_ok=True,parents=True)
        if not target.exists(): os.link(src,target)
        assert sha(target)==d,n
    assert set(files)=={p.relative_to(root).as_posix() for p in root.rglob('*') if p.is_file()}
    write(normal/'static.json',dict(baseline,version=721,root=str(root),launcher=str(root/'逐光.exe'),exe=str(root/game.exe),
          hashes={n:r[1] for n,r in files.items()},sourceHashes=b['sourceHashes']))
    write(normal/'plan.json',dict(version=721,testOnly=False,hostRestored=b['hostRestored'],normalExecutableSHA=b['sha256'],acceptancePlanSHA256=lock['planSHA256']))


def captures():
    seed=ev/'Vessel459/native/20261111-155234-985967/snowowl.json'
    for height in (720,1080):
        folder=out/str(height)
        if not (folder/'captures.json').exists():
            capture.observe_stop_request()
            game.capture('CoolingService',folder=folder,height=height,seed=seed,base_version=721,base_content_only=True,fixed_step=True)


def verify():
    p=read(normal/'acceptance-plan.json')
    lock=acceptance.freeze(normal,721)
    native=read(private/'reopen.json')
    checks={}
    def check(name,file,field):
        checks[name]=dict(receipt=str(file),sha256=sha(file),assertions=['/'+field])
    images=[]
    for height in (720,1080):
        folder=out/str(height)
        snap=read(folder/'phase-108.json')
        m=snap['presentationMetrics']
        trace=read(folder/'captures.json')
        safety=read(folder/'client-safety.json')
        baseline=read(build.parent/'stock'/str(height)/'phase-108.json')['presentationMetrics']
        assert m['cabinetBindings']['mesh']==native['asset']+'.SM_C03_Cooling_A'
        assert trace['testOnly'] is False and trace['clientSha256']==b['sha256'] and safety['exitCode']==0
        for old,new in zip(baseline['samples'],m['samples'],strict=True):
            assert all(old[k]==new[k] for k in ('file','state','camera','rotation','exposure'))
        rec=normal/f'client{height}.json'
        write(rec,dict(passed=snap['passed'] and snap['actualPackagedClient'] and m['passed'],normalEntry=m['normalEntry'],
            sha256=b['sha256'],pid=None,resolution=[height*16//9,height],nativeWindows=safety['windows'],osInput=snap['osInput'],
            personalSaveAccessed=snap['personalSaveAccessed'],output=str(folder),testOnly=trace['testOnly']))
        check(f'affected-client-{height}',rec,'passed')
        if height==720: check('normal-entry',rec,'normalEntry')
        for name,digest in trace['images'].items():
            images.append(dict(height=height,state=Path(name).stem,path=str(folder/name),sha256=digest,sourceReceipt=str(rec)))
    from cooling_a_service import STOCK, P16, compare, triangles
    import numpy as np
    stock=triangles(STOCK)
    lip=np.array([[[-305,276.5,100],[-239,276.5,100],[-239,276.5,140]],[[-305,276.5,100],[-239,276.5,140],[-305,276.5,140]]])
    bad=compare(stock,np.concatenate([stock,lip]),read(P16/'data/views.json'))
    good=read(private/'geometry.json')['samples']
    ok=native==read(private/'import.json') and all(not r['reviewPoints'] for r in good.values())
    caught=all(r['reviewPoints'] for r in bad.values())
    rec=normal/'native.json'
    write(rec,dict(passed=bool(ok and caught),serviceSurfaceClear=ok,negativeLedgeRejected=caught,sourceHashes=p['sourceHashes'],geometry=good))
    check('focused-native',rec,'serviceSurfaceClear')
    check('audit-negative',rec,'negativeLedgeRejected')
    rec=normal/'workflow.json'
    matches=all(sha(root/n)==h for n,h in read(normal/'static.json')['hashes'].items())
    write(rec,dict(passed=matches,inputHashes=p['inputs'],packageVerified=matches))
    check('workflow-tests',rec,'packageVerified')
    inspection=read(normal/'image-inspection.json')
    assert inspection['images']==[i['sha256'] for i in images]
    write(normal/'visual-review.json',dict(inspection,images=images,sha256=b['sha256']))
    write(normal/'acceptance.json',dict(checks=checks,visualReview=str(normal/'visual-review.json'),planSHA256=lock['planSHA256']))
    write(normal/'acceptance-verified.json',acceptance.verify(normal,721))


def install():
    prior=read(previous.parent/'desktop-installation.json')
    assert all(sha(Path(row['path']))==row['sha256'] for row in prior['links'])
    release.OUT,release.DEST=normal,dest
    client=release.playable
    client.OUT,client.DEST,client.paths,client.OLD=normal,dest,release.paths,previous/'installed.json'
    if not (normal/'installed.json').exists(): client.install(720,721)
    installed=read(normal/'installed.json')
    assert sha(Path(prior['executable']))==b['sha256']
    assert all(sha(Path(installed['target'])/n)==h for n,h in installed['hashes'].items())
    write(out/'desktop-installation.json',dict(prior,version=721,task='MAIN721',executableSha256=b['sha256'],
          rollback=installed['rollback'],addedDisplayFiles=sorted(set(installed['hashes'])-set(read(previous/'installed.json')['hashes']))))


if __name__=='__main__':
    {'prepare':prepare,'captures':captures,'verify':verify,'install':install}[sys.argv[1]]()
