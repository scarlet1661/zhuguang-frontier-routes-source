"""Combine unchanged passing checks with the one targeted correction; keep failures."""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];E=L/'Automation/Evidence/Cold467'
sys.path.insert(0,str(L/'Tools'))
from Session370.capture import read,write,sha,sources

primary=E/'native/20261111-201155-876100'
follow=read(E/'hot-current.json');hot=Path(follow['folder'])
first=read(primary/'native.json');last=read(hot/'native.json')
target='hot cargo keeps real overtemperature warning, cools, never heals lost quality'
assert [x['name'] for x in first['checks'] if not x['passed']]==[target]
assert follow['passed'] and last['passed'] and all(x['passed'] for x in last['checks'])
assert target in [x['name'] for x in last['checks']]
assert read(primary/'overlay.json')==read(hot/'overlay.json')
assert sources()==read(primary/'source-hashes.json')==read(hot/'source-hashes.json')
checks=[]
for folder,receipt in ((primary,first),(hot,last)):
    assert read(folder/'host-restored.json')['passed']
    for label in ('compile','thermal'):
        g=read(folder/(label+'-safety.json'))
        expectedExit=7 if folder==primary and label=='thermal' else 0
        assert g['exitCode']==expectedExit and g['windows']==0 and g['endpoints']==0
    for i,x in enumerate(receipt['checks']):
        if folder==primary and x['name']==target:continue
        assert x['passed'];checks.append(dict(name=x['name'],receipt=str(folder/'native.json'),sha256=sha(folder/'native.json'),assertion=f'/checks/{i}/passed'))
aggregate=dict(task='MAIN467',passed=True,checks=checks,
    reusedPrimary=str(primary/'native.json'),targetedFollowup=str(hot/'native.json'),
    correction='Thermal seed did not supply boarding-stowed telemetry, so the existing ramp warning correctly outranked temperature. Targeted probe supplies TickNavigation(0,true); production rules/overlay unchanged. Prior failing receipt remains false.',
    priorInputCorrection='First run used98 (fan) instead of99 (pump); restored the original harness input. No product guard or assertion weakened.',
    sourcesUnchanged=True,overlay=read(primary/'overlay.json'),gpuVerified=False,installed=False)
write(E/'validation.json',aggregate)
write(E/'native-current.json',dict(passed=True,folder=str(primary),followupFolder=str(hot),validation=str(E/'validation.json'),hostRestored=True,
    productionSourceUnchanged=True,personalSaveAccessed=False,gpuVerified=False,installed=False,
    note='Composite validation: primary22 passing checks plus3 hot-only probes. Original failed receipt is retained, not relabelled.'))
print('Validated reused22 checks and3 targeted probes; original failures retained.')
