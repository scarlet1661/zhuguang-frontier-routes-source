"""Prepare only MAIN583 engineering inputs; do not stage, compile or launch."""
import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True
from check_scope import C, E, L, ref, sha, verify
sys.path.insert(0, str(L/'Tools'))
from Workflow import shared_markdown as md


def read(p):
    return json.loads(p.read_bytes())


def write(p, v):
    raw = (json.dumps(v, ensure_ascii=False, indent=2)+'\n').encode('utf-8')
    if p.exists():
        assert p.read_bytes() == raw, str(p)
    else:
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(raw)


def main():
    contract = read(C)
    assert not Path(contract['main']['outputPackage']).exists(), 'Candidate now exists: review delivery instead'
    prior = read(L/'Automation/Evidence/RockC579/integration-preparation.json')
    for k in ('parent', 'graphSource', 'acceptedNativeEvidence', 'normalConvention'):
        assert sha(Path(prior[k]['path'])) == prior[k]['sha256'], k
    # This checks the new target wiring, not the reused UV/parser algorithms:
    # an accidentally selected previous RockC delivery must never be admitted.
    wrong = L.parent/'Starship-Interior/artifacts/gameplay-art/ART-WORLD-13-belt-mine-rocks-v1/candidate-rockc-p1/fbx/SM_W04_Mine_RockC.fbx'
    try:
        verify(wrong)
    except AssertionError as error:
        rejection = dict(rejected=True, reason=str(error), candidate=ref(wrong))
    else:
        raise AssertionError('Previous RockC accepted as the new RockMain target')
    write(E/'wrong-target-rejection.json', dict(passed=True, probe=rejection,
        scope='One new contract/target wiring probe. Existing parser/UV boundary tests are reused, not rerun.',
        authorCandidateReceived=False, reusedChecker=ref(L/'Tools/RockC579/check_scope.py')))
    source = L/'Tools/RockC579/observer.inl'
    observer = source.read_text(encoding='utf-8')
    for old, new in [('RockC579','RockMain583'), ('rockC579','rockMain583'), ('rockc579','rockmain583'),
                     ('SM_W04_Mine_RockC','SM_W04_Mine_RockMain'), ('belt_mine/005','belt_mine/007')]:
        assert old in observer, old
        observer = observer.replace(old, new)
    observer = observer.replace('original RockC query, the accepted mother rock',
        'original RockMain query, accepted RockC and the mother rock')
    dst = Path(__file__).parent/'observer.inl'
    raw = observer.encode('utf-8')
    if dst.exists():
        assert dst.read_bytes() == raw
    else:
        dst.write_bytes(raw)
    prep = dict(task='MAIN583', status='prepared-awaiting-frozen-candidate', contract=ref(C),
        targetInstance='belt_mine/007/finish568', source=contract['main']['source'],
        baseline=contract['main']['native'], sourceCounts=contract['main']['geometry'],
        parent=prior['parent'], graphSource=prior['graphSource'], acceptedNativeEvidence=prior['acceptedNativeEvidence'],
        normalConvention=prior['normalConvention'], scalarParameters=prior['scalarParameters'],
        fixedGraphConstants=prior['fixedGraphConstants'], textureParameters=prior['textureParameters'],
        importSettings=prior['importSettings'], collision=prior['collision'],
        nativeCheck=ref(Path(__file__).parent/'check_scope.py'),
        wrongTargetProbe=ref(E/'wrong-target-rejection.json'), observer=ref(dst),
        observerBasis=ref(source), views=ref(E/'views.json'),
        captureBudget=4, captureOrder='720 before/after first; clear failure ends the test, otherwise 1080 before/after.',
        naturalRoute='outer_hub to belt_mine; normal elapsed time; declared exterior orbit; hold only same-pose pairs.',
        protection='All other component meshes/materials, including original query, accepted RockC/mother rock and 61 environment instances.',
        gate='Do not stage the observer, alter production selection or build before frozen candidate scope/material/native acceptance.',
        limits='Preparation only. No candidate, native run, new screenshots or visual acceptance.',
        compiled=False, nativeRun=False, clientRun=False, gpuVerified=False, installed=False,
        personalSaveAccessed=False, previousGoalTurn='progress: MAIN582 installed; MAIN583 author scope and references delivered',
        currentGoalTurn='progress: target-specific admission, wrong-package rejection and ordinary capture preparation completed',
        noProgressTurns=0, liveHandle=None)
    write(E/'preparation.json', prep)
    block='''MAIN583 工程准备 N583-01：尚无source-rockmain-p1或冻结candidate-rockmain-p1，不把派工记录当作正在运行。新增Tools/RockMain583/check_scope.py仅复用已验RockC严格UV0/TBN与原始FBX解析；一条定向反例确认误选上一RockC包会被拒绝，旧解析/几何/法线测试未重跑。1280面/642顶点、槽位和来源按本契约锁定；已备普通进近四张同位对照观察器，保护已装RockC、母岩、原query与61环境实例。

准备记录RockMain583/preparation.json；观察器仅在Tools，未放进运行时、未编译、未运行Unreal/GPU，不改正式资产或桌面MAIN582。候选冻结后接范围/配方检查与隔离导入，复用MAIN578父材质和普通对照路径；只有新UV/材质风险需验证。主备派工不变，不重发提示词、不启动重复渲染，个人档/Unity/冻结包保持。
'''
    for p in (L/'Docs/ArtRequests.md',L.parent/'Starship-Interior/docs/并行开发.md'):
        md.insert_before(p,'## MAIN582 · 单块 RockC',block,identity='MAIN583 工程准备 N583-01')
    print(json.dumps(dict(preparation=str(E/'preparation.json'), wrongTargetRejected=True,
        observerStaged=False, candidateReceived=False),ensure_ascii=False))


if __name__ == '__main__':
    main()
