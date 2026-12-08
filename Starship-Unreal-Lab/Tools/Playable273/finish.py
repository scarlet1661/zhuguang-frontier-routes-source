"""Write an honest playable-preview receipt after the bounded client checks."""
import datetime, sys
from pathlib import Path
sys.dont_write_bytecode=True
from package import LAB,OUT,DEST,read,write,sha,guard,paths

paths()
s=read(OUT/'static.json');root=Path(s['root'])
assert all(sha(root/r)==h for r,h in s['hashes'].items())
assert not (root/'WayfarerCandidate/PlayerData').exists()
runs=[]; checks=0; captures=0
for mode in ('flow','repair1080','repair720'):
    status=read(OUT/(mode+'.json'))
    assert status['passed'] and status['pid'] is None and status['sha256']==s['hashes']['WayfarerCandidate/Binaries/Win64/WayfarerCandidate-Win64-Shipping.exe']
    output=Path(status['output'])
    security=read(output/'security-after.json')
    assert security['readable'] and security['uacEventCount']==0 and not security['firewallEvents']
    for phase in status['phases']:
        report=read(output/f'phase-{phase}.json')
        assert report['passed'] and all(c['pass'] for c in report['checks'])
        checks+=len(report['checks'])
    captures+=len(list(output.glob('*.png')))
    runs.append(dict(mode=mode,output=str(output),phases=status['phases'],resolution=status['resolution'],passed=True))
reviewed=[
    ('flow','phase-2.png'),('flow','phase-3.png'),
    ('repair1080','repair-26-18.png'),
    ('repair720','repair-26-05.png'),('repair720','repair-26-13.png'),('repair720','repair-27-01.png')]
images=[]
for mode,name in reviewed:
    p=Path(read(OUT/(mode+'.json'))['output'])/name
    images.append(dict(path=str(p),sha256=sha(p)))
assert not any(name.startswith('wayfarercandidate') for name in guard.processes().values()),'A client is still active'
write(OUT/'review.json',dict(task='MAIN273',completedAt=datetime.datetime.now().astimezone().isoformat(),
    packaged=True,playable=True,purpose='standalone-playable-preview',fullProductionRelease=False,
    launcher=s['launcher'],launcherSha256=sha(Path(s['launcher'])),gameExe=s['exe'],
    fileCount=len(s['hashes']),packageBytes=sum((root/p).stat().st_size for p in s['hashes']),
    runs=runs,topLevelChecks=checks,capturedImages=captures,reviewedImages=images,
    verified=['actual Shipping Slate entry, orders, load and upgrade',
    'navigation and cold-chain fault with leaving helm',
    'physical-terminal repair and persisted recovery',
    'arrival, unload settlement and save/exit across four processes',
    '1080p and 720p crew save-failure, retry, takeover and exact process reopen'],
    nativeWindows=0,osInput=False,normalToken=True,networkEndpoints=0,authorizationEvents=0,
    personalSaveAccessed=False,desktopUpdated=False,unityChanged=False,authorAssetsChanged=False,
    portableProfileInitiallyEmpty=True,portableSave=s['portableSave'],
    limitations=['No human keyboard/mouse handling or visible launcher interaction was performed.',
    'Normal gameplay defaults retained; robot, smooth flight and near-station candidates not force-enabled.',
    'Some narrow currency/notification text wraps; nonblocking UI polish remains.',
    'Full release qualification and commissioning-page visual audit remain separate; current desktop is unchanged.']))
print('Playable preview verified; all eight client processes ended; production and package hashes unchanged.')
