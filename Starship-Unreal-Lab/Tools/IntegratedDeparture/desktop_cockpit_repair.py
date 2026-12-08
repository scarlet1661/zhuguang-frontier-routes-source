"""Verify, then update the existing desktop cockpit, keeping the original profiles and both rollback versions."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time

LAB=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(LAB/'Tools'))
from Workflow import cockpit1010 as release
from Workflow.builds import load,digest,write,safe
from cockpit_views import camera


def synchronize_editor(install=False,revision='r15',previous='r12'):
    old=LAB/release.ART/('native-'+previous)
    new=LAB/release.ART/('native-'+revision)
    def native_files(folder):
        d=folder/'host/Content/K01HelmNative'
        return {f.relative_to(d):f for f in d.rglob('*') if f.is_file()}
    left,right=native_files(old),native_files(new)
    if not left.keys()<=right.keys():raise ValueError('A retained editor asset has been removed')
    sources=[(p,LAB/'Content/K01HelmNative'/name,left.get(name)) for name,p in right.items()]
    sources.append((new/'shipping-flightdeck.json',LAB/'Content/Vessels/K01/flightdeck.json',old/'shipping-flightdeck.json'))
    pending=[]
    for source,dest,prior in sources:
        sha=digest(source); prev=digest(prior) if prior else None
        found=digest(dest) if dest.exists() else None
        if found==sha:continue
        if found!=prev:raise ValueError('Local editor content differs from approved baseline: '+str(dest))
        pending.append((source,dest,sha))
    if install:
        for source,dest,sha in pending:
            dest.parent.mkdir(parents=True,exist_ok=True)
            with tempfile.NamedTemporaryFile(dir=dest.parent,delete=False,suffix='.k01-update') as f:
                tmp=Path(f.name)
            try:
                shutil.copyfile(source,tmp)
                if digest(tmp)!=sha:raise ValueError('Incomplete native editor asset')
                os.replace(tmp,dest)
            finally:tmp.unlink(missing_ok=True)
        if any(digest(src)!=digest(dst) for src,dst,_ in sources):raise ValueError('Editor reread failed')
    return dict(totalFiles=len(sources),newNative=len(right)-len(left),updatedFiles=len(pending),
        source=load(LAB/release.ART/('craft-'+revision)/'assembly.json')['source'])


def review_file(path,revision):
    root=LAB/'Automation/WorkRelay/art-reviews'
    if path.parent!=root:raise ValueError('Expected the personal Max art-review record')
    r=load(path)
    if r.get('status','').startswith('waiting_quota_'):
        nomination=Path(r['nomination']).resolve(strict=True)
        n=load(nomination)
        if (nomination.parent!=root or n.get('finalRevision')!=revision.upper() or time.time()>=r['resetAtUtc']
                or (root/(n['ticket']+'.json')).is_file()):
            raise ValueError('Max quota exception does not apply to this candidate')
        inputs=n['images']
        status='deferred-quota'
    else:
        if r.get('session')!='7df13862-21a8-501a-a36e-8ca2bfb8b810' or r.get('error') or not r.get('answer','').strip():
            raise ValueError('No real Max visual review received')
        inputs=r['images']
        status='reviewed'
    if (not any(('craft-'+revision) in Path(k).parts for k in inputs)
        or any(digest(safe(LAB.parent/k,LAB.parent))!=h for k,h in inputs.items())):
        raise ValueError('Review does not refer to the final cockpit photographs')
    return dict(status=status,maxReviewed=status=='reviewed',proof=str(path),sha256=digest(path),images=inputs)


def verify_desktop(target,old,new,record,revision):
    if record.get('personalSaveAccessed') or not record['installed'] or Path(record['target'])!=target:
        raise ValueError('Unexpected desktop installation')
    rollback=Path(record['rollback']); earlier=Path(old['rollback'])
    previous=load(LAB/'Automation/Evidence/K01HelmDesktop/normal/installed.json')
    if (not all(digest(rollback/k)==h for k,h in old['hashes'].items())
        or not all(digest(earlier/k)==h for k,h in previous['hashes'].items())
        or not all(digest(target/k)==h for k,h in new['hashes'].items())):
        raise ValueError('Installed program or one of its two rollback sets is incomplete')
    destination=LAB/release.OUT/('desktop-smoke-'+revision)
    camera.helm.NATIVE=LAB/release.ART/('native-'+revision);camera.helm.CLIENT=target;camera.helm.REPORT=destination
    name={'r14':'starboard-screen-pillar','r15':'demist-service-clean','r16':'port-screen-pillar','r17':'demist-service-clean'}[revision]
    camera.JOINTS['starboard-screen-pillar']=([556.21,138.65,167.70],[646.19,167.98,135.40],57)
    camera.JOINTS['port-screen-pillar']=([556.21,-138.65,167.70],[646.19,-167.98,135.40],57)
    result=destination/'receipt.json'
    if not result.exists():
        camera.helm.observe(target/release.EXE,1080,camera.frames([name]),'haven')
        folder=destination/'haven/1080'
        phase=load(folder/'phase-108.json');inst=load(folder/'installation.json');image=folder/(name+'.png')
        if (not phase['actualPackagedClient'] or not phase['passed'] or not all(x['pass'] for x in phase['checks'])
          or any(phase[k] for k in ('personalSaveAccessed','nativeWindow','osInput')) or phase['presentationMetrics']['missing']
          or phase['presentationMetrics']['modules']!=58 or inst['geometry']!=load(camera.helm.NATIVE/'cooked.json')['glbSHA256']
          or inst['client']!=release.HASH or inst['views'][image.name]!=digest(image)):raise ValueError('Desktop capture failed')
        write(result,dict(passed=True,exe=release.HASH,desktop=str(target),image=str(image),imageSHA256=digest(image),geometry=inst['geometry'],
            isolatedProfile=True,personalSaveAccessed=False,raw=str(folder/'phase-108.json')))
    r=load(result)
    if (not r['passed'] or r['exe']!=release.HASH or r['geometry']!=load(camera.helm.NATIVE/'cooked.json')['glbSHA256']
        or r['imageSHA256']!=digest(Path(r['image']))):raise ValueError('Invalid desktop capture')
    return result


def install(judgement,proof,revision):
    out=LAB/release.OUT/('normal-'+revision); olddir=LAB/release.BASE
    old=load(olddir/'installed.json');ordinary=load(out/'static.json')
    target=Path(old['target'])
    desktop_file=LAB/release.OUT/'desktop-installation.json'
    desktop=load(desktop_file)
    if desktop['version'] not in (1009,1010) or not all(digest(Path(row['path']))==row['sha256'] for row in desktop['links']):
        raise ValueError('Existing desktop identity changed')
    source=review_file(proof.resolve(strict=True),revision)
    synchronize_editor(revision=revision)
    release.finish(LAB,judgement,revision)
    write(out/'review-sources.json',dict(codex=judgement,**source))
    if not (out/'installed.json').is_file():
        subprocess.run([sys.executable,LAB/'Tools/Workflow/planned_release.py','install','--version','1010',
            '--evidence',out,'--previous-receipt',olddir/'installed.json'],cwd=LAB,check=True,creationflags=subprocess.CREATE_NO_WINDOW)
    record=load(out/'installed.json')
    actual=verify_desktop(target,old,ordinary,record,revision)
    editor=synchronize_editor(install=True,revision=revision)
    write(out/'editor-installation.json',dict(passed=True,**editor))
    archived=olddir/'desktop-installation-at-1009.json'
    if desktop['version']==1009 and not archived.exists():shutil.copyfile(desktop_file,archived)
    desktop.update(task='MAIN1010',version=1010,previousVersion=1009,rollback=record['rollback'],
        previousRollback=old['rollback'],programReceipt=str(out/'installed.json'),visualReview=str(out/'visual-review.json'),
        ordinaryClientSmoke=str(actual),freshDesktopCapture=True,reusedShippingEvidence=True)
    write(desktop_file,desktop)
    subprocess.run([sys.executable,LAB/'Tools/Workflow/versions.py','--check'],cwd=LAB,check=True,creationflags=subprocess.CREATE_NO_WINDOW)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('action',choices=['freeze','check-editor','install'])
    p.add_argument('--revision',choices=['r14','r15','r16','r17'],default='r17')
    p.add_argument('--judgement');p.add_argument('--max-review',type=Path)
    args=p.parse_args()
    if args.action=='freeze':release.freeze(LAB,args.revision)
    elif args.action=='check-editor':print(synchronize_editor(revision=args.revision))
    elif args.judgement and args.max_review:install(args.judgement,args.max_review,args.revision)
    else:p.error('Installation needs the actual cockpit visual judgment and Max evidence')
