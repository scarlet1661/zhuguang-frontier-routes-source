"""MAIN223: retain bounded engineering and inspected GPU conclusions, no installation."""
from pathlib import Path
import hashlib, json, datetime
LAB=Path(__file__).resolve().parents[1]
E=LAB/'Automation/Evidence/InterceptorP2-20261029'
read=lambda p:json.loads(p.read_text(encoding='utf-8-sig'))
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=2),encoding='utf-8')
def main():
    cpu=read(E/'cpu-review.json');buffers=read(E/'native-buffers.json')
    n=read(E/'native-run.json');g=read(E/'gpu-run223.json');out=Path(g['evidence'])
    assert cpu['passed'] and buffers['passed']
    assert read(Path(n['evidence'])/'status.json')['passed']
    assert read(out/'status.json')['passed'] and read(out/'probes-result.json')['passed']
    changed=[k for k,h in read(out/'protected-before.json').items() if sha(LAB/k)!=h]
    assert not changed,changed
    art=LAB.parent/'Starship-Interior/artifacts/gameplay-art'
    frozen={}
    for rel,digest in (
        ('ART-GP-007-interceptor-visual-v1/staging-p2','da17ab6a61bf1ff9e1fc0fcfdabe8afa8522e60dbd416cad6b1137b30fbba557'),
        ('ART-GP-007-interceptor-grey-v1/staging-p1','4758cb4b97a6cadf806bc49893f44f1acfe4b9f313b5f35a2ceb512ab7ea5eb1'),
        ('ART-GP-007-interceptor-grey-v1/staging-p1-notes','7aeb0f226c8752909a59b977b2fc993963d94d9cf432c9c71702aed5fd7e706d'),
        ('ART-GP-006-NPC-engineer-v1/staging-p1-r3','8623baf2cf7caa3acdebdff06da8b842069bb7452468524ada6901b07a3c5364')):
        p=art/rel;assert sha(p/'SHA256SUMS.txt')==digest
        rows=(p/'SHA256SUMS.txt').read_text(encoding='utf-8-sig').splitlines();count=0
        for row in rows:
            if not row.strip():continue
            h,r=row.split(maxsplit=1);r=r.strip().lstrip('*');f=(p/r).resolve()
            assert f.is_relative_to(p.resolve()) and sha(f)==h.lower(),r
            count+=1
        frozen[rel]={'sha256':digest,'verifiedFiles':count}
    first=read(out/'lighting1/preview.json')
    auto=[r for r in first['images'] if r['view'].startswith('auto-')]
    sequence=[max(range(3),key=lambda i:r['lodColorPixels'][i]) for r in auto]
    assert sequence==[0,0,1,1,1,2,1,1,1,0,0]
    preview=read(out/'preview.json');assert len(preview['images'])==20
    images={p.name:sha(p) for p in out.glob('*.png')}
    assert len(images)==31
    result=dict(task='MAIN223-P2',reviewedAt=datetime.datetime.now().astimezone().isoformat(),
        prototypeAccepted=True,blockingRepairs=[],installed=False,combatEnabled=False,desktopChanged=False,
        authorFlagsUnchanged=True,frozen=frozen,productionProtectedFilesUnchanged=True,
        cpu=dict(passed=True,checks=len(cpu['checks']),collisionSamples=cpu['collisionSamples']),
        native=dict(passed=True,host=n['host'],bufferChecks=len(buffers['checks']),
                    collisionMotionChecks=len(read(out/'probes-result.json')['checks']),
                    movingQueryCollisions='isolated fixture doors and barrel carriage; not production damage volumes'),
        gpu=dict(passed=True,scope='isolated Unreal SceneCapture, 1600x900, 76 degree FOV, controlled inspection lights and game tonemap',
                 automaticLodSequence=sequence,approximateSwitchDistanceM=[45,140],forcedBoundaryPairsInspected=True,
                 reviewedAppearance='No missing faces, pink/unmapped materials, conspicuous normal inversion or motion interference in sampled views. Red and hazard stripes usable; metallic pods readable at near/medium range.',
                 distanceLimit='At 240 m craft is roughly 40 px; silhouette only, fine subsystem identification is not verified.',
                 exposure='Initial inspection rig overexposed. Retained lighting1 failure evidence; reduced only isolated light intensity and inspected 20 replacement images.',
                 fullPlayVerified=False,humanHandlingVerified=False,images=images),
        deferred=['Ground/berth clearance and deploy interlock in actual encounters','Gameplay hit volumes, damage, AI and weapon feedback','Whole-game combat lighting and pursuit interaction'],
        nonblocking=['Tiny bevel corner seam colours and LOD1 389 dilation texels: no repack required at current normal viewing distances'],
        nextClaudeTask='ART-GP-008-P1: five basic combat feedback resources; blocker-first, then immediately main task',
        evidence={'native':n['evidence'],'gpu':g['evidence']},personalSaveAccessed=False,unityChanged=False)
    write(E/'review.json',result)
    write(LAB/'Docs/ArtContracts/ART-GP-007-P2-main223-engineering.json',result)
    s=read(out/'status.json');s.update(visualInspectionPending=False,isolatedVisualReviewPassed=True,fullPlayVerified=False);write(out/'status.json',s)
    print(json.dumps({'prototypeAccepted':True,'autoLod':sequence,'blockingRepairs':0,'frozenFileCounts':[v['verifiedFiles'] for v in frozen.values()]},ensure_ascii=False))
if __name__=='__main__':main()
