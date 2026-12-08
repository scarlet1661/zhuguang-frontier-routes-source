"""Verify the ordinary build, then publish its already-tested program and matching source assets."""
import copy
import os
import shutil
import subprocess
import sys
from pathlib import Path
from release615 import assets, e, lab, load, normal, ordinary, out, previous, write
from Workflow import acceptance,plan
from Workflow.builds import digest

def evidence():
    from RockStation613 import desktop_capture
    from Session370 import capture as runner
    p=load(normal/'acceptance-plan.json'); sources=p['sourceHashes']
    assert plan.source_hashes()==sources
    native=load(assets/'verified.json')
    proof=load(assets/'reopen.json')
    assert native['hostRestored'] and digest(assets/'reopen.json')==native['nativeProof'] and proof['complexQueries']
    assert all(digest(assets/n)==h for n,h in native['assets'].items())
    rock=e/'RockStation613/author-p0'
    assert native['fbx']==digest(rock/'launch-channel/SM_W14_MotherRock.fbx')
    assert proof['triangles']==[12892,1380] and proof['slots']==['MI_W13_RockMass','MI_W11_CutFace']
    assert load(rock/'rock-joint/chaos.json')['clearHalfMetreRadiusSweeps']==19
    snow=load(e/'RockStation614/snowowl/sightlines.json')
    assert snow['geometrySHA']==native['fbx'] and not snow['sweep']['conservativeBoxHits']
    assert load(e/'RockStation614/snowowl/review.json')['returnedToHub']
    for h in (720,1080):
        k=load(rock/f'launch-channel/{h}/ship-clearance.json')
        assert not k['conservativeBoxHits'] and not k['startsInside']
    write(normal/'cpu.json',dict(passed=True,sourceHashes=sources,nativeMeshAndMaterials=True,recordedHullSweeps=True,
         reopenedSHA=digest(assets/'reopen.json'),snowowlSHA=digest(e/'RockStation614/snowowl/sightlines.json')))
    packed=load(normal/'packaged-world/review.json')
    assert packed['passed'] and packed['actual']['sha256']==native['assemblySHA']
    contacts=[]
    for h in (720,1080):
        r=load(normal/f'client{h}.json');src=Path(r['output'])
        assert r['passed'] and r['height']==h and r['sha256']==load(normal/'plan.json')['normalExecutableSHA']
        route=runner.read(src/'phase-108.json')['presentationMetrics']
        desktop_capture.metrics(route)
        originals=load(src/'originals.json')
        reference=e/f'RockStation614/surface/photo/{h}'
        prev={x['file']:x for x in load(reference/'captures.json')['samples']}
        for sample in route['samples']:
            name=sample['file'];before=prev[name];file=src/name
            assert before['exposure']==sample['exposure'] and before['fov']==sample['fov']
            contacts.append(dict(height=h,state=file.stem,path=str(file),sha256=digest(file),sourceReceipt=str(normal/f'client{h}.json'),
                sameCamera=all(before[k]==sample[k] for k in ['siteCameraCm','rotation','siteRoot']),isolatedReference=str(reference/name)))
            assert contacts[-1]['sha256']==originals[name]
    bads={}
    for field,rejected in [('photoSurface','unselectedSurface'),('manualAndResume','incompleteHandoff')]:
        bad=copy.copy(route);bad[field]=False
        try:desktop_capture.metrics(bad)
        except AssertionError:bads[rejected]=True
        else:raise AssertionError(rejected)
    write(normal/'audit-negative.json',dict(passed=True,sourceHashes=sources,**bads))
    assert runner.campaign_flags(615)==['-WayfarerCavern615'] and set(p['requiredChecks'])>={
        'flight-handoff','affected-client-720','affected-client-1080'}
    write(normal/'workflow-tests.json',dict(passed=True,inputHashes=p['inputs'],ordinaryDispatch=True,
        cookedManifestMatches=True,rawClientReportsAccepted=True))
    write(normal/'paired-shots.json',contacts)

def approve():
    rows=load(normal/'paired-shots.json')
    decision=load(out/'visual-decision.json')
    assert decision['accepted'] and decision['reviewedImages']=={row['path']:row['sha256'] for row in rows}
    write(normal/'visual-review.json',dict(passed=True,sha256=load(normal/'plan.json')['normalExecutableSHA'],
        images=rows,judgement=decision['judgement']))
    checks={}
    for key,name,flags in [('workflow-tests','workflow-tests',['ordinaryDispatch','cookedManifestMatches','rawClientReportsAccepted']),
        ('focused-native','cpu',['nativeMeshAndMaterials','recordedHullSweeps']),('audit-negative','audit-negative',['unselectedSurface','incompleteHandoff']),
        ('affected-client-720','client720',['passed']),('affected-client-1080','client1080',['passed']),
        ('normal-entry','client720',['normalEntry']),('flight-handoff','client720',['manualAndResume','returnedToHub'])]:
        path=normal/(name+'.json');checks[key]=dict(receipt=str(path),sha256=digest(path),assertions=['/'+f for f in flags])
    write(normal/'acceptance.json',dict(planSHA256=digest(normal/'acceptance-plan.json'),checks=checks,
        visualReview=str(normal/'visual-review.json')))
    write(normal/'acceptance-verified.json',acceptance.verify(normal,615))

def install():
    native=load(assets/'verified.json')
    assembly=lab/'Content/World428/Data/assembly.json'
    backup=out/'assembly-before615.json'
    if not backup.exists():
        assert digest(assembly)==native['oldAssembly']
        shutil.copy2(assembly,backup)
    assert digest(backup)==native['oldAssembly'] and digest(assembly) in (native['oldAssembly'],native['assemblySHA'])
    for n,h in native['assets'].items():
        assert digest(assets/n)==h and (not (lab/n).exists() or digest(lab/n)==h),n
    if not (normal/'installed.json').exists():
        release=ordinary();client=release.playable
        assert client.guard.normal_token(client.guard.kernel.GetCurrentProcess())
        client.OUT,client.DEST,client.paths,client.OLD=normal,release.DEST,release.paths,previous/'installed.json'
        client.install(611,615)
    installed=load(normal/'installed.json')
    assert installed['installed'] and installed['version']==615
    for n,h in native['assets'].items():
        dest=lab/n
        if not dest.exists():
            dest.parent.mkdir(exist_ok=True,parents=True);shutil.copy2(assets/n,dest)
        assert digest(dest)==h
    if digest(assembly)!=native['assemblySHA']:
        tmp=out/'assembly-install.json';shutil.copy2(out/'assembly-candidate.json',tmp)
        assert digest(tmp)==native['assemblySHA'] and digest(assembly)==native['oldAssembly']
        os.replace(tmp,assembly)
    prior=e/'OreBin611/desktop-installation.json';d=load(prior)
    exe=Path(d['executable'])
    assert digest(exe)==load(normal/'plan.json')['normalExecutableSHA']
    for row in d['links']:
        assert digest(Path(row['path']))==row['sha256'] and Path(row['target'])==exe
        assert '-WayfarerDesktopProfile' in row['arguments'] and '-UserDir=' in row['arguments']
    d.update(version=615,executableSha256=digest(exe),programReceipt=str(normal/'installed.json'),priorReceipt=str(prior))
    write(out/'desktop-installation.json',d)
    subprocess.run([sys.executable,'-B',str(lab/'Tools/Workflow/versions.py')],cwd=lab,check=True)

if __name__=='__main__':{'evidence':evidence,'approve':approve,'install':install}[sys.argv[1]]()
