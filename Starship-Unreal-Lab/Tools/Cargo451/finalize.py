"""Accept the changed scope only after independent baseline comparison."""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
LAB=Path(__file__).resolve().parents[2];E=LAB/'Automation/Evidence/Cargo451'
sys.path.insert(0,str(LAB/'Tools'))
from Session370.capture import read,write,sha,sources
core=E/'native/20261111-121531-182971';journey=E/'native/20261111-121251-844617'
base=read(E/'baseline-current.json');baseline=Path(base['folder'])
assert base['completed'] and base['hostRestored']
hashes=sources();assert hashes==base['productionSourceHashes']==read(core/'production-source-hashes.json')==read(journey/'production-source-hashes.json')
assert read(core/'candidate.json')==read(journey/'candidate.json')==read(E/'candidate.json')
for folder in (core,journey,baseline):assert read(folder/'host-restored.json')['passed']
assert read(journey/'journey.json')['passed'] and read(journey/'reopen.json')['passed']
assert read(core/'core-run.json')['passed']
domains=read(core/'core-comparison.json')['domains'];assert all(r['passed'] or r['failures']==r['baselineFailures'] for r in domains.values())
now=read(core/'k01-oracle.json');old=read(baseline/'k01-oracle.json')
def failures(r):return [c['name'] for c in r['checks'] if not c.get('pass',c.get('passed',False))]
assert failures(now['labelVerification'])==failures(old['labelVerification'])
assert now['mountVerification']==old['mountVerification']
for r in (now,old):
    assert not r['packingFailures'] and all(t['pass'] and t['mismatches']==0 for t in r['transfers'])
    assert r['caseFramesVerified'] and r['meshPresentationVerified'] and r['assetsResolved'] and r['contactsMatchVisibility']
    assert r['maxCaseFrameErrorCm']==0 and r['maxRoverBasisErrorCm']<.25
assert now['packingStates']==old['packingStates'] and now['frames']==old['frames']
def ref(p):return dict(path=str(p),sha256=sha(p))
write(E/'cargo-comparison.json',dict(scopePassed=True,aggregatePassed=now['passed'],baselineAggregatePassed=old['passed'],
 candidate=ref(core/'k01-oracle.json'),baseline=ref(baseline/'k01-oracle.json'),
 packingStates=now['packingStates'],transferFrames=now['frames'],caseFrameCount=now['caseFrameCount'],
 maxCaseFrameErrorCm=now['maxCaseFrameErrorCm'],maxRoverBasisErrorCm=now['maxRoverBasisErrorCm'],
 unchangedLabelFlowFailures=failures(now['labelVerification']),
 unchangedMountFailure='The historical wrapper expects SourceData/CargoLabels163/proposal-faces.json, absent in this host. No label art or mounting changed; this audit is NOT passed.',
 note='Scoped movement, packing, assets and contact checks passed; both aggregate reports remain false. No new failure versus freshly compiled production baseline.'))
write(E/'native-current.json',dict(task='MAIN451',passed=True,folder=str(core),journeyFolder=str(journey),
 productionSourceHashes=hashes,candidate=read(E/'candidate.json'),hostRestored=True,personalSaveAccessed=False,gpuVerified=False,installed=False,
 baseline=ref(E/'baseline-current.json'),cargoComparison=ref(E/'cargo-comparison.json'),
 limits='Scoped custom cargo/native components and K01 movement verified. Full legacy cargo aggregate and 12 core baseline failures are NOT green. Synthetic geometry; no actual C03 hull, playable switch, Shipping or GPU validation.'))
print('MAIN451 scoped verification complete; legacy aggregate failures explicitly retained.')
