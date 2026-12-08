"""Finish and install the inspected ordinary build without writing into the player's profile."""
from pathlib import Path
import os
import shutil
import subprocess
import sys
import time
from tempfile import NamedTemporaryFile

LAB=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(LAB/'Tools'))
from Workflow import integrated1009 as release
from Workflow.builds import digest,load,write


def confirm_installed_view(target,program):
    sys.path.insert(0,str(LAB/'Tools/K01HelmIntegration'))
    import stage_client as helm
    destination=LAB/release.OUT/'desktop-smoke-r12'
    receipt=destination/'receipt.json'
    source=target/release.EXE
    if digest(source)!=program['hashes'][release.EXE]:
        raise ValueError('Installed executable differs from the approved program')
    if receipt.exists():
        recorded=load(receipt)
        if recorded['exe']==digest(source) and recorded['geometry']==load(LAB/release.NATIVE/'cooked.json')['glbSHA256'] and digest(Path(recorded['image']))==recorded['imageSHA256']:
            return receipt
    name='pilot-workspace-clean'
    helm.CLIENT,helm.REPORT,helm.NATIVE=target,destination,LAB/release.NATIVE
    helm.observe(source,1080,helm.angles([name]),'haven')
    folder=destination/'haven/1080'
    phase=load(folder/'phase-108.json')
    installation=load(folder/'installation.json')
    geometry=load(helm.NATIVE/'cooked.json')
    image=folder/(name+'.png')
    metrics=phase['presentationMetrics']
    if (not phase['actualPackagedClient'] or not phase['passed'] or any(phase[k] for k in ('personalSaveAccessed','osInput','nativeWindow'))
        or not phase['checks'] or not all(v['pass'] for v in phase['checks']) or metrics['missing']
        or metrics['modules']!=geometry['modules'] or installation['geometry']!=geometry['glbSHA256']
        or installation['client']!=release.BIN_SHA or digest(image)!=installation['views'][image.name]):
        raise ValueError('Installed original-client photograph failed validation')
    write(receipt,dict(passed=True,exe=release.BIN_SHA,source=str(source),geometry=geometry['glbSHA256'],modules=metrics['modules'],
        image=str(image),imageSHA256=digest(image),rawReceipt=str(folder/'phase-108.json'),personalSaveAccessed=False))
    return receipt


def editor_update(install=False):
    """Allow only the audited native packages and assembly over the public R7 editor assets."""
    base=LAB/release.NATIVE.with_name('native-r7-finish')/'host/Content/K01HelmNative'
    new=LAB/release.NATIVE/'host/Content/K01HelmNative'
    target=LAB/'Content/K01HelmNative'
    packages={p.relative_to(base):p for p in base.rglob('*') if p.is_file()}
    additions={p.relative_to(new):p for p in new.rglob('*') if p.is_file()}
    if not packages.keys()<=additions.keys():
        raise ValueError('Inherited editor package is absent from the final native source')
    records=[]
    for name,src in additions.items():
        if src.suffix not in ('.uasset','.ubulk','.uexp'): raise ValueError('Unrecognized editor package: '+str(src))
        records.append((src,target/name,digest(packages[name]) if name in packages else None))
    doc='WayfarerCandidate/Content/Vessels/K01/flightdeck.json'
    records.append((LAB/release.NATIVE/'shipping-flightdeck.json',LAB/'Content/Vessels/K01/flightdeck.json',
                    load(LAB/release.BASE/'static.json')['hashes'][doc]))
    delta=[]
    for src,dst,old in records:
        current=digest(dst) if dst.is_file() else None
        selected=digest(src)
        if current==selected: continue
        if current!=old: raise ValueError('Local editor change: '+str(dst))
        delta.append((src,dst,selected))
    if install:
        for src,dst,new_sha in delta:
            dst.parent.mkdir(parents=True,exist_ok=True)
            with NamedTemporaryFile(dir=dst.parent,suffix='.importing',delete=False) as f: temp=Path(f.name)
            try:
                shutil.copyfile(src,temp)
                if digest(temp)!=new_sha: raise ValueError('Incomplete editor asset copy: '+str(temp))
                os.replace(temp,dst)
            finally:
                temp.unlink(missing_ok=True)
        if any(digest(src)!=digest(dst) for src,dst,_ in records):raise ValueError('Editor installation readback differs')
    return dict(nativePackages=len(additions),newPackages=len(additions)-len(packages),updatedFiles=len(delta),
                publicBaseline=str(base),editableSource=load(LAB/release.REVIEW/'assembly.json')['source'],
                flightdeck=digest(records[-1][0]),geometry=load(LAB/release.NATIVE/'cooked.json')['glbSHA256'])


def read_visual_decision(report,quota_deferred):
    directory=LAB/'Automation/WorkRelay/art-reviews'
    proof=load(report)
    if not report.is_relative_to(directory):
        raise ValueError('Expected the project art review record')
    if quota_deferred:
        nomination=Path(proof['nomination']).resolve(strict=True)
        if (nomination.parent!=directory or not proof['status'].startswith('waiting_quota_')
            or time.time()>=proof['resetAtUtc']):
            raise ValueError('The registered Max quota wait has expired or names a different reviewer')
        request=load(nomination)
        if (request['finalRevision']!='R12' or (directory/(request['ticket']+'.json')).exists()
            or request['supplementaryEvidence'].get((Path(LAB.name)/release.NORMAL/'static.json').as_posix())!=digest(LAB/release.NORMAL/'static.json')
            or any(digest(LAB.parent/k)!=v for table in ('images','supplementaryEvidence','panoramaOriginals') for k,v in request[table].items())):
            raise ValueError('The pending review does not identify this exact staged candidate and its photographs')
        return dict(status='deferred-quota',quotaRecord=str(report),quotaRecordSHA256=digest(report),resetAtUtc=proof['resetAtUtc'],
                    nomination=str(nomination),nominationSHA256=digest(nomination),maxReviewed=False)
    if (proof.get('error') or not proof.get('answer','').strip() or proof.get('session')!='7df13862-21a8-501a-a36e-8ca2bfb8b810'
        or not any('craft-r12' in Path(k).parts for k in proof['images'])
        or any(digest(LAB.parent/k)!=v for k,v in proof['images'].items())):
        raise ValueError('A completed final-version Max review and the observed source images are required')
    return dict(status='reviewed',maxReviewed=True,maxReview=str(report),maxReviewSHA256=digest(report))


def install(review,max_review,quota_deferred=False):
    out=LAB/release.NORMAL
    parent=LAB/release.BASE
    prior=load(parent/'installed.json');base=load(parent.parent/'desktop-installation.json')
    target=Path(prior['target'])
    if not all(digest(Path(link['path']))==link['sha256'] for link in base['links']):
        raise ValueError('Desktop entry changed since 1008')
    report=max_review.resolve(strict=True)
    evidence=read_visual_decision(report,quota_deferred)
    original=LAB/release.OUT/'desktop-before-haven/receipt.json'
    before=load(original)
    if not before['passed'] or before['sourceSHA256']!=prior['hashes'][release.EXE] or before['sourceProfileAccessed']:
        raise ValueError('Original Haven departure or public desktop configuration changed')
    entry=release.OUT/'final-entry-r12'
    selection=load(LAB/entry/'capture-source.json')
    static=out/'static.json'
    program=load(static)
    if (selection['stageSHA256']!=digest(static) or selection['client']!=release.BIN_SHA
        or selection['cockpit']!=program['hashes']['WayfarerCandidate/Content/Vessels/K01/flightdeck.json']
        or selection['modules']!=load(LAB/release.NATIVE/'cooked.json')['modules']
        or selection['proof']!=load(LAB/entry/'shipping/local/receipt.json')
        or selection['videoSHA256']!=digest(LAB/entry/'review/launch-to-helm-1080p.mp4')):
        raise ValueError('Title-to-cockpit capture used a different assembly')
    write(out/'review-sources.json',dict(codex=review,**evidence,
          originalDesktopVoyage=str(original),titleCapture=str(LAB/entry/'capture-source.json')))
    review=review+('。Max 达到额度，依用户授权采用主开发实拍验收；Max 单独标为延后待审。' if quota_deferred else '。独立 Max 原始审稿 '+str(report)+'。')
    editor_update()
    release.finish(LAB,review,
        entry/'shipping/local/receipt.json',
        release.OUT/'four-screens/shipping/online-carry-forward.json')
    if not (out/'installed.json').exists():
        subprocess.run([sys.executable,LAB/'Tools/Workflow/planned_release.py','install',
          '--version','1009','--evidence',out,'--previous-receipt',parent/'installed.json'],cwd=LAB,
          check=True,creationflags=subprocess.CREATE_NO_WINDOW)
    result=load(out/'installed.json')
    if Path(result['target'])!=target or result['personalSaveAccessed'] or not result['installed']:
        raise ValueError('Unexpected desktop target or save access')
    if digest(target/release.EXE)!=release.BIN_SHA or any(digest(Path(result['rollback'])/k)!=v for k,v in prior['hashes'].items()):
        raise ValueError('Desktop executable or 1008 rollback validation failed')
    observed=confirm_installed_view(target,result)
    editor=editor_update(install=True)
    write(out/'editor-installation.json',dict(passed=True,**editor))
    base.update(task='MAIN1009',version=1009,previousVersion=1008,executableSha256=release.BIN_SHA,rollback=result['rollback'],
        programReceipt=str(out/'installed.json'),visualReview=str(out/'visual-review.json'),
        freshDesktopCapture=True,reusedShippingEvidence=True,ordinaryClientSmoke=str(observed))
    write(out.parent/'desktop-installation.json',base)
    subprocess.run([sys.executable,LAB/'Tools/Workflow/versions.py','--check'],cwd=LAB,
                   creationflags=subprocess.CREATE_NO_WINDOW,check=True)


if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--approved-review',required=True,help='Actual visual acceptance of the ordinary client captures')
    p.add_argument('--max-review',type=Path,required=True)
    p.add_argument('--quota-deferred',action='store_true',help='Use the explicitly authorised quota wait and registered R12 nomination')
    args=p.parse_args()
    install(args.approved_review,args.max_review,args.quota_deferred)
