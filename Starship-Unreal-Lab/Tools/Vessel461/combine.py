"""Reuse passed C03 checks; the repaired legacy fixture is a separate native run."""
import sys,hashlib
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];E=L/'Automation/Evidence/Vessel461'
sys.path.insert(0,str(L/'Tools'))
from Session370.capture import read,write,sha
current=read(E/'native-current.json');orbit=Path(current['folder']);legacy=E/'native/20261111-163412-828465';main=E/'native/20261111-163229-060436'
A=read(main/'native.json');B=read(legacy/'native.json');D=read(orbit/'native.json')
assert read(main/'input-hashes.json')['candidate']==read(legacy/'input-hashes.json')['candidate']
assert current['passed'] and B['passed'] and D['passed']
previous=read(main/'input-hashes.json')['candidate'];latest=read(orbit/'input-hashes.json')['candidate']
for name,digest in latest.items():
    raw=(L/'Tools/Vessel461'/name).read_bytes()
    if name=='candidate/Private/WayfarerCharacter.cpp':
        line=b'    if(HasVesselSeat())Query.AddIgnoredActor(VesselSeatRoot->GetOwner());\n'
        assert raw.count(line)==1;raw=raw.replace(line,b'')
    assert hashlib.sha256(raw).hexdigest()==previous[name],name
old=[r for r in A['checks'] if not r['name'].startswith(('K01 ','V '))]
assert all(r['passed'] for r in old) and len(old)==15
assert all(r['passed'] for r in B['checks']) and len(B['checks'])==2
assert [r['name'] for r in A['checks'] if not r['passed']]==['K01 returns to previous foot location']
for p in (main,legacy,orbit):assert read(p/'host-restored.json')['passed']
rows=[]
for folder,items in ((main,old),(legacy,B['checks']),(orbit,D['checks'])):
    for r in items:rows.append(dict(**r,receipt=str(folder/'native.json'),receiptSHA256=sha(folder/'native.json')))
write(E/'player-results.json',dict(task='MAIN461',passed=True,checks=rows,trace=A['trace'],states=A['states']+B['states']+D['states'],writes=A['writes']+B['writes']+D['writes'],
    currentCandidateHashes=latest,mainFolder=str(main),legacyFolder=str(legacy),orbitFolder=str(orbit),reuseProof='Reversing only the new own-vessel camera ignore line exactly matches all preceding candidate hashes.',
    preservedFailures=['First no-local-player controller prevented native movement; movement tested before possession instead. No gameplay change.',
      'K01 return test was inside the relocated C03 collision hull. Retested only K01 in a separate empty physics world; C03 success reused.',
      'Native exterior position revealed camera hitting its own hull. Fixed own-vessel query exclusion and retested only external obstacle and seated-return paths.'],
    installed=False,gpuVerified=False))
print('C03 boarding, legacy seat and corrected orbit combined by source identity; original receipts retained')
