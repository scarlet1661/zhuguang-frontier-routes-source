"""Verify the ordinary desktop build on an isolated damaged freight campaign."""
import ctypes
import json
import sys
from pathlib import Path
from return309 import release, stability

crew_work='--crew-work' in sys.argv
if crew_work:sys.argv.remove('--crew-work')
kit_port='--port-supply' in sys.argv
if kit_port:sys.argv.remove('--port-supply')
drive_work='--drive-work' in sys.argv
if drive_work:sys.argv.remove('--drive-work')
version=342 if drive_work else 341
release.OUT=release.E/('DriveWork342/normal' if drive_work else 'Yard341/normal-r2')
release.DEST=release.LAB/'Builds'/('Wayfarer-Playable-342' if drive_work else 'Wayfarer-Playable-341-r2')
modes=('drivework720','drivework1080','flow','1080') if drive_work else ('yard720','yard1080','flow','1080')

if crew_work:
    drive_work=True
    version=344
    release.OUT=release.E/'Crew344/final'
    release.DEST=release.LAB/'Builds/Wayfarer-Playable-344-final'
    modes=('crewdrive720','crewdrive1080','flow','1080')

if kit_port:
    drive_work=True
    version=345
    release.OUT=release.E/'Supply345/normal'
    release.DEST=release.LAB/'Builds/Wayfarer-Playable-345'
    modes=('portkit720','portkit1080','flow','1080')

def install():
    out=release.OUT
    plan=release.read(out/'plan.json')
    normal=plan['normalExecutableSHA']
    assert plan['hostRestored'] and not plan['testOnly']
    for mode in modes:
        run=release.read(out/('flight1080.json' if mode=='1080' else mode+'.json'))
        assert run['passed'] and run['pid'] is None and run['sha256']==normal
        assert not any(run.get(k) for k in ('personalSaveAccessed','nativeWindows','osInput'))
        if mode.startswith(('yard','drivework','crewdrive','portkit')):
            assert run['baseSeedSha256' if drive_work else 'seedSha256']==release.read(out.parent.parent/'Return340/development.json')['seedSha256']
            if drive_work:
                fixture=Path(run['fixture']).resolve()
                base=(release.DEST/'Windows/WayfarerCandidate/Automation/Verification').resolve()
                assert fixture.parent==base and fixture.name.startswith('save_package_')
                assert run['syntheticOpeningCredits']==1010 and release.sha(fixture/'audit-seed.json')==run['seedSha256']==release.read(out/(modes[0]+'.json'))['seedSha256']
                campaign=json.loads(release.read(fixture/'campaign-unreal.json')['payload'])
                economy=campaign['economy']
                transactions=[entry for entry in economy['ledger'] if entry['kind'].startswith('kit_')]
                assert [row['kind'] for row in transactions]==['kit_buy','kit_install']
                assert transactions[0]['port']=='haven' and transactions[0]['delta']<0
                assert transactions[1]['delta']==0 and transactions[1]['source']=='cabinet'
                assert campaign['credits']==1010+transactions[0]['delta']-(80 if crew_work else 0) and economy['repair_kits']==0
                if crew_work:
                    assert campaign['engineer']['employed'] and campaign['engineer']['escrow']==80
                assert campaign['ship_drive']['starboard_drive']['patched'] and round(campaign['ship_drive']['starboard_drive']['capacity']*100)==83
            evidence=Path(run['output'])
            visual=release.read(out/'visual-review.json')
            assert visual['passed'] and visual['normalExecutableSHA']==normal
            frames=['yard-inspect','yard-quote','yard-own','stopover-order']
            if drive_work:frames+=['drive-damaged','drive-equipped','drive-patched']
            if crew_work:frames+=['crew-arrived','crew-bypass','crew-console']
            if kit_port:frames+=['choice','haven','port-nokit','port-supply','port-retry']
            for frame in frames:
                name='return-'+frame+'.png'
                assert release.sha(evidence/name)==visual[mode][name]
    assert release.read(out.parent/'stability/verified.json')['candidateAccepted']
    assert release.read(out/'static.json')['sourceHashes']==release.playable.candidate.hashes(release.LAB)
    client=release.playable
    client.OUT,client.DEST,client.paths=out,release.DEST,release.paths
    client.OLD=release.E/('Yard341/normal-r2/installed.json' if drive_work else 'Inset333/normal/installed.json')
    if crew_work:client.OLD=release.E/'Freight343/normal/installed.json'
    if kit_port:client.OLD=release.E/'Crew344/final/installed.json'
    client.install(344 if kit_port else 343 if crew_work else 341 if drive_work else 333,version)

if __name__=='__main__':
    ctypes.windll.kernel32.SetErrorMode(0x8003)
    mode,=sys.argv[1:]
    if mode=='build':release.build(version)
    elif mode in modes:release.smoke(mode)
    elif mode=='stability':stability()
    elif mode=='install':install()
    else:raise ValueError(mode)
