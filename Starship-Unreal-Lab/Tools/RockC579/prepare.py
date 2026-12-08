"""Prepare the existing-parent binding boundary, without launching Unreal."""
import ast
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2]
A=L.parent/'Starship-Interior'
E=L/'Automation/Evidence/RockC579'
S=L/'Automation/Evidence/RockMaterial578'
C=L/'Docs/ArtContracts/ART-WORLD-13-rockc-material-main579.json'
sys.path.insert(0,str(L/'Tools'))
from Workflow import shared_markdown as md

read=lambda p:json.loads(p.read_bytes())
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
ref=lambda p:dict(path=str(p),sha256=sha(p))
def write(p,d):p.write_bytes((json.dumps(d,ensure_ascii=False,indent=2)+'\n').encode('utf-8'))

contract=read(C)
graph=L/'Tools/RockMaterial578/material_graph.py'
tree=ast.parse(graph.read_text('utf-8-sig'))
assign=next(n for n in ast.walk(tree) if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='required' for t in n.targets))
required=ast.literal_eval(assign.value)
recipe=read(Path(contract['main']['material']['recipe']['path']))
fixed={key:recipe['parameters'][key] for key in ('SecondRotationDeg','SecondOffset')}
scalars=sorted(required-set(fixed))
assert fixed=={'SecondRotationDeg':37,'SecondOffset':[.37,.61]}
assert read(S/'native-r3/reload.json')['passed']
assert read(S/'native-verification.json')['passed']
parent=L/'Content/World428/RockMaterial578/Materials/M_W14_RockTwoScale.uasset'
assets=read(S/'production-install.json')['files']
assert sha(parent)==assets[str(parent.relative_to(L)).replace('\\','/')]
decision=dict(task='MAIN579',scope='Reuse of the actually installed MAIN578 parent; no graph changes',
    parent=ref(parent),graphSource=ref(graph),acceptedNativeEvidence=ref(S/'native-verification.json'),
    scalarParameters=scalars,fixedGraphConstants=fixed,
    textureParameters=['Macro','DetailBC','DetailN','DetailORM'],
    normalConvention=ref(S/'normal-convention.json'),
    targetInstance='belt_mine/005/finish568',
    runtimeEntry='AWayfarerWorld::ConfigureMineRock568; select a new private mesh for this ID only after candidate acceptance',
    sharedInstancesRemainUnchanged=True,otherRockCEnvironmentInstances=14,
    collision='Original query stays; private visual is NoCollision',
    importSettings='Import existing normals; recompute MikkTSpace tangents; full precision UVs; preserve material slot name',
    nativeExpectedTool=ref(L/'Tools/RockC579/check_scope.py'),
    newNativeRun=False,newGameRun=False,candidateAccepted=False,personalSaveAccessed=False)
write(E/'integration-preparation.json',decision)
contract['main']['material']['scalarParameters']=scalars
contract['main']['material']['fixedGraphConstants']=fixed
contract['main']['material']['bindingPreparation']=ref(E/'integration-preparation.json')
contract['main']['material']['parentConstraint']='SecondRotationDeg=37 and SecondOffset=[0.37,0.61] are graph constants, not MI parameters. Keep them unchanged; use listed scalar and texture parameters only.'
write(C,contract)
# Earlier tool-calibration receipts remain historical and keep their contract
# SHA; this clarification does not alter their tested FBX boundary.
prep=read(E/'preparation.json')
candidate=A/'artifacts/gameplay-art/ART-WORLD-13-belt-mine-rocks-v1/candidate-rockc-p1'
author_source=candidate.parent/'source-rockc-p1'
prep.update(contract=ref(C),integration=ref(E/'integration-preparation.json'),
    scopeChecker=ref(L/'Tools/RockC579/check_scope.py'),strictBoundaryEvidence=ref(E/'strict-boundary-probes.json'),
    continuationAudit=dict(previousTurn='progress: MAIN578 installed and MAIN579 issued',
        currentTurn='progress: strict FBX gate and actual shared-parent parameter boundary prepared',
        consecutiveNoProgressTurns=0,observedUtc=datetime.now(timezone.utc).isoformat(),
        sourceExists=author_source.exists(),candidateExists=candidate.exists(),liveHandle=None),
    next='Receive the frozen MAIN579 candidate. Do not import a placeholder or repeat accepted MAIN578 captures.')
write(E/'preparation.json',prep)
note='''MAIN579 工程准备 N579-01：候选与制作源尚未出现，不将聊天派工视为作者正在运行。复用MAIN568解析器新增Tools/RockC579/check_scope.py，保留逐记录身份/仅UV0与对应TBN允许变化；两项新反例（对象身份漂移、其它UV层改写）均拒绝，旧位置/法线/ByVertice解析测试不重跑。此结果仅为检查入口，不称作者/原生/画面通过。

实际已装MAIN578父材质接入界限已核：10个Scalar和4个Texture参数可通过私有MI覆盖；副纹理旋转37度与偏移[0.37,0.61]是图常量，不能当MI参数改。契约已补明确列表和integration-preparation.json，三张照片图继续按SHA复用，只替换belt_mine/005/finish568，14个其它RockC环境实例不动。没有启动引擎/封包/GPU，没有新图；桌面仍MAIN578。本轮进展为接入准备，下一实质验收依赖作者冻结候选；不重复已验母岩，也不扩大制作范围。'''
for p in (L/'Docs/ArtRequests.md',A/'docs/并行开发.md'):
    md.insert_before(p,'## MAIN578 · 真实岩面参考驱动的母岩材质重做（Codex，2026-11-16）',note,identity='MAIN579 工程准备 N579-01：')
prompt=E/'claude-prompt.txt';raw=prompt.read_bytes()
append='\n工程补充 N579-01：已装父材质中的 SecondRotationDeg=37、SecondOffset=[0.37,0.61] 为固定图常量，不是 MI 参数，请保持。可覆盖的十个 Scalar 与四个 Texture 名称见 RockC579/integration-preparation.json；不为旋转或偏移重建父材质。主备范围和最多两版不变。\n'.encode('utf-8')
assert b'N579-01' not in raw
prompt.write_bytes(raw+append)
write(E/'document-check-n579-01.json',dict(passed=True,contract=ref(C),
    integration=ref(E/'integration-preparation.json'),strictBoundary=ref(E/'strict-boundary-probes.json'),
    sourceAndCandidateObservedAbsent=not author_source.exists() and not candidate.exists(),
    newRuntimeTests=False,sharedMarkdownCanonical=all(p.read_bytes()==md.crlf(p.read_bytes()) for p in (L/'Docs/ArtRequests.md',A/'docs/并行开发.md'))))
print(json.dumps(dict(scalarParameters=scalars,fixedConstants=fixed,sourceExists=author_source.exists(),candidateExists=candidate.exists(),newGameRun=False)))
