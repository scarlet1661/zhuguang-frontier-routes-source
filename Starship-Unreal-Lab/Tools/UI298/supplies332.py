"""Cook and inspect the campaign repair kit procurement and return, then install the reviewed executable."""
import json
import sys
from pathlib import Path
from PIL import Image
from return309 import release, stability

inset='--inset' in sys.argv
if inset:sys.argv.remove('--inset')
version=333 if inset else 332
release.OUT=release.E/('Inset333/normal' if inset else 'Supplies332-final/normal')
release.DEST=release.LAB/('Builds/Wayfarer-Playable-333-r2' if inset else 'Builds/Wayfarer-Playable-332-final')
modes=('supply720','supply1080','flow','1080')+(('locker1080',) if inset else ())

def review():
    root=release.OUT
    program=release.read(root/'plan.json')['normalExecutableSHA']
    views={}
    for mode in modes:
        receipt=release.read(root/('flight1080.json' if mode=='1080' else mode+'.json'))
        assert receipt['passed'] and receipt['pid'] is None and receipt['sha256']==program
        assert not any(receipt.get(k) for k in ('personalSaveAccessed','nativeWindows','osInput'))
        if mode.startswith('locker'):
            metrics=release.read(Path(receipt['output'])/'phase-83.json')['presentationMetrics']
            assert metrics['passed'] and 0<metrics['robotClearanceCm']<500
            assert [(r['frame'],r['kits']) for r in metrics['samples']]==[('full',2),('pull',1),('one',1),('empty',0)]
        if not mode.startswith('supply'):continue
        evidence=Path(receipt['output'])
        buy=release.read(evidence/'phase-84.json')['presentationMetrics']
        reload=release.read(evidence/'phase-85.json')['presentationMetrics']
        assert buy['passed'] and reload['passed'] and buy['issued'] and buy['stored']==1 and reload['stored']==2
        assert buy['firstPrice']>0 and reload['balance']==6060-buy['firstPrice']-buy['secondPrice']
        fixture=Path(receipt['fixture']).resolve()
        assert fixture.parent==(release.DEST/'Windows/WayfarerCandidate/Automation/Verification').resolve()
        backup,=fixture.glob('campaign-unreal.json.upgrade-v1-*')
        old,new=release.read(backup),release.read(fixture/'campaign-unreal.json')
        before,after=json.loads(old['payload']),json.loads(new['payload'])
        assert old['version']==1 and before['credits']==6060 and 'repair_kits' not in before['economy']
        assert new['version']==15 and after['credits']==reload['balance']
        assert after['economy']['repair_kits']==2 and not after['economy']['kit_issued']
        views[mode]={}
        for name in (('counter','locker','walkway','entry') if inset else ('counter','locker')):
            img=evidence/f'supply-{name}.png'
            with Image.open(img) as im:
                assert list(im.size)==receipt['resolution']
            views[mode][name]=dict(path=str(img),sha256=release.sha(img))
    release.write(root.parent/'review.json',dict(executable=program,views=views))
    return program

if __name__=='__main__':
    mode,=sys.argv[1:]
    if mode=='build':release.build(version)
    elif mode in modes:release.smoke(mode)
    elif mode=='stability':stability()
    elif mode in ('review','install'):
        program=review()
        if mode=='install':
            visual=release.read(release.OUT.parent/'visual-acceptance.json')
            assert visual['passed'] and visual['program']==program
            assert release.read(release.OUT.parent/'stability/verified.json')['candidateAccepted']
            data=release.read(release.OUT/'static.json')
            assert data['sourceHashes']==release.playable.candidate.hashes(release.LAB) and not data['testOnly']
            release.write(release.OUT/'visual-review.json',dict(passed=True,normalExecutableSHA=program))
            client=release.playable
            client.OUT,client.DEST,client.paths=release.OUT,release.DEST,release.paths
            client.OLD=release.E/('Supplies332-final/normal/installed.json' if inset else 'Locker331/normal/installed.json')
            client.install(version-1,version)
    else:raise SystemExit('unknown mode')
