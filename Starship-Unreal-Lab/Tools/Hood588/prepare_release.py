"""Reuse native acceptance; wire one hood surface into an ordinary comparison."""
import ast, hashlib, importlib, json, sys
from datetime import datetime, timezone
from pathlib import Path
sys.dont_write_bytecode = True
L = Path(__file__).resolve().parents[2]
E = L / 'Automation/Evidence/Hood588'
O = E / 'normal'
R = L / 'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private'
sys.path.insert(0, str(L / 'Tools'))
from Workflow import plan, shared_markdown as md
from Hood588.check_frames import metrics, STATES
read = lambda p: json.loads(p.read_bytes())
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()


def write(p, value):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes((json.dumps(value, ensure_ascii=False, indent=2) + '\n').encode())


def replace(s, a, b):
    assert s.count(a) == 1, (a, s.count(a))
    return s.replace(a, b, 1)


assert not O.exists() and read(E / 'native-verification.json')['passed']
assets = read(E / 'native/assets.json')['assets']
assert len(assets) == 4
for n, h in assets.items():
    assert sha(L / 'Automation/Work/Release382Assets' / n) == h and not (L / n).exists()
changes = {}
p = R / 'WayfarerExteriorPresentation411.h'
s = p.read_text('utf8')
s = replace(s, '{TEXT("part_02479"),2,1658}};', '{TEXT("part_02479"),2,1658},{TEXT("part_02463"),3,1222}};')
s = replace(s, 'inline FString Asset(const FPart& P)\n{', 'inline FString Asset(const FPart& P)\n{\n    if(FString(P.Id)==TEXT("part_02463"))return TEXT("/Game/Wayfarer/Inspection588/K01Hood/Meshes/part_02463.part_02463");')
s = replace(s, '    const bool Hull=FString(P.Id)==TEXT("part_02484");', '''    if(FString(P.Id)==TEXT("part_02463")){
        if(A.Num()!=2||B.Num()!=3)return false;
        for(int I=0;I<2;++I)if(B[I].MaterialSlotName!=A[I].MaterialSlotName||B[I].MaterialInterface!=A[I].MaterialInterface)return false;
        return B[2].MaterialSlotName==FName(TEXT("mat_k01hood588"))&&B[2].MaterialInterface&&
            B[2].MaterialInterface->GetPathName()==TEXT("/Game/Wayfarer/Inspection588/K01Hood/Materials/MI_K01Hood588.MI_K01Hood588");
    }
    const bool Hull=FString(P.Id)==TEXT("part_02484");''')
s = replace(s, 'MAIN421 right hull material continuity applied (5 visual parts)', 'MAIN588 reviewed exterior set applied (6 visual parts)')
changes[p] = s.encode()

# Preserve the already proven natural MAIN584 camera setup, but swap only the hood.
p = R / 'WayfarerHood588Audit.inl'
assert not p.exists()
s = (R / 'WayfarerRockMain583Audit.inl').read_text('utf8').replace('RockMain583', 'Hood588').replace('rockmain583', 'hood588').replace('rockMain583', 'hood588')
s = s.replace('One natural hub -> mine trip.', 'Natural hub -> mine approach, ending immediately after the material pair.').replace('old/new rock', 'old/new hood')
s = replace(s, '  for(auto* C:All)if(C->ComponentTags.Contains(TEXT("belt_mine/007/finish568")))Visuals.Add(C);', '''  for(TActorIterator<AActor> It(R.GetWorld());It;++It){
   auto* C=Cast<UStaticMeshComponent>(It->GetRootComponent());if(!C)continue;
   All.AddUnique(C);if(It->ActorHasTag(TEXT("part_02463")))Visuals.Add(C);
  }''')
s = s.replace('/Game/World428/Finish568/Meshes/SM_W04_Mine_RockMain', '/Game/Wayfarer/Meshes/batch_013_part_02463')
s = replace(s, '/Game/World428/Hood588/Meshes/SM_W04_Mine_RockMain', '/Game/Wayfarer/Inspection588/K01Hood/Meshes/part_02463')
s = replace(s, 'FString(TEXT("near-exterior"))', 'FString(TEXT("hood-front"))')
s = replace(s, '{"component",Visuals[0]->GetPathName()}', '{"collision",int(Visuals[0]->GetCollisionEnabled())},{"overrides",Visuals[0]->OverrideMaterials.Num()},{"component",Visuals[0]->GetPathName()}')
start = s.index('  // Every other station mesh/material binding')
end = s.index('  ActionsDone=true;', start)
s = s[:start] + '''  // Keep every other ship/station mesh and material binding unchanged.
  for(auto* C:All)if(C!=Visuals[0])ProtectedAssets.Add(C,AssetBinding(C));
  if(Visuals[0]->GetCollisionEnabled()!=ECollisionEnabled::NoCollision)return Fail(TEXT("hood588 no collision"));
''' + s[end:]
start = s.index(' if(Group==1){')
end = s.index(' if(!Pairing){', start)
s = s[:start] + s[end:]
s = replace(s, ' ++Group;Variant=0;\n Pairing=false;return {};', ' Record("otherAssetsUnchanged",ProtectedUnchanged());\n return End(B(EnvironmentChecks,"otherAssetsUnchanged"));')
changes[p] = s.encode()
p = R / 'WayfarerPackageAudit.cpp'
s = p.read_text('utf8')
a = '#include "WayfarerRockMain583Audit.inl"'
s = replace(s, a, a + '\n#include "WayfarerHood588Audit.inl"')
a = '    if(Phase==108&&FParse::Param(FCommandLine::Get(),TEXT("WayfarerRockMain583")))'
s = replace(s, a, '    if(Phase==108&&FParse::Param(FCommandLine::Get(),TEXT("WayfarerHood588"))){if(auto Result=Hood588(R,*Person)){PresentationMetrics=Result;Check(TEXT("ordinary K01 hood material"),B(Result,"passed"));Finish(R);}return;}\n' + a)
changes[p] = s.encode()
p = L / 'Tools/UI298/release.py'
s = p.read_text('utf8')
a = '    originals={f:f.read_bytes() if f.exists() else None for f in changes}'
stage = '''    if version>=588:
        hood=read(E/'Hood588/native/assets.json')
        assert hood['passed'] and hood['importedAndReopened'] and len(hood['assets'])==4
        for name,digest in hood['assets'].items():
            rel=Path(name);assert rel.as_posix().startswith('Content/Wayfarer/Inspection588/K01Hood/')
            src=LAB/'Automation/Work/Release382Assets'/rel;assert sha(src)==digest
            changes[HOST/rel]=src.read_bytes()
        changes[config]+=b'\\n[/Script/UnrealEd.ProjectPackagingSettings]\\n+DirectoriesToAlwaysCook=(Path="/Game/Wayfarer/Inspection588/K01Hood")\\n'
'''
changes[p] = replace(s, a, stage + a).encode()
p = L / 'Tools/Session370/capture.py'
s = p.read_text('utf8')
s = replace(s, '        if phase==108 and r.get("baseVersion")==586:', '        if phase==108 and r.get("baseVersion")==588:\n            from Hood588.check_frames import metrics\n            metrics(p)\n        elif phase==108 and r.get("baseVersion")==586:')
s = replace(s, 'def campaign_flags(version):', 'def campaign_flags(version):\n    if version==588:return ["-WayfarerHood588"]')
s = replace(s, '        normal_roots = {', '        normal_roots = {\n            (LAB/"Automation/Evidence/Hood588/normal").resolve(): (588,"Hood588"),')
s = replace(s, '580,581,582,584,586) else {125', '580,581,582,584,586,588) else {125')
changes[p] = s.encode()
pins = {'Automation/Work/Release382Assets/' + n: h for n, h in assets.items()}
pins[(R / 'WayfarerExteriorPresentation411.h').relative_to(L).as_posix()] = hashlib.sha256(changes[R / 'WayfarerExteriorPresentation411.h']).hexdigest()
p = L / 'Tools/Workflow/plan.py'
s = p.read_text('utf8')
a = '    # MAIN586: exact visual-only reuse22; original environment query/transform/context code kept.'
s = replace(s, a, '    # MAIN588: exact native-verified single hood material; all geometry/query unchanged.\n    hood588=' + repr({n.lower(): h for n, h in pins.items()}) + "\n    if path in hood588 and digest(LAB/str(name))==hood588[path]: return 'visual'\n" + a)
changes[p] = s.encode()
for p, data in changes.items():
    if p.suffix == '.py':
        ast.parse(data)
rows = []
for p, data in changes.items():
    backup = E / 'release-before' / p.relative_to(L)
    assert not backup.exists()
    before = p.read_bytes() if p.exists() else None
    if before is not None:
        backup.parent.mkdir(parents=True, exist_ok=True)
        backup.write_bytes(before)
    p.write_bytes(data)
    rows.append(dict(path=p.relative_to(L).as_posix(), beforeSHA256=hashlib.sha256(before).hexdigest() if before else None, afterSHA256=sha(p), backup=str(backup) if before else None))
write(E / 'release-integration.json', dict(task='MAIN588', files=rows, privateAssets=assets, productionAssetsChanged=False, desktopInstalled=False, previousDesktop='MAIN584'))
importlib.reload(plan)
paths = sorted(set([r['path'] for r in rows] + list(pins) + ['Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/WayfarerEnvironment585Audit.inl'] + ['Tools/Hood588/' + n for n in ('prepare_release.py', 'capture.py', 'release.py', 'check_frames.py')]))
q = plan.create(paths, task='MAIN588', publish=True, impacts=['visual'], surfaces=1, baseline='Automation/Evidence/RockMain583/normal/static.json', scope_review='One original 115-face hood surface, 1222 total triangles unchanged. Reuse CPU/native reopen acceptance. Preserve all other meshes/materials and lighting. Same natural MAIN584 700m approach camera; one ordinary before/after pair per resolution, hold session only for pair and stop immediately. 720 visible benefit required before 1080 or desktop promotion. No old route/economy/repair suite repetition.')
assert not q['fullRegression'], [(n, plan.classify(n)) for n in paths if plan.classify(n) == 'core']
write(O / 'acceptance-plan.json', q)
write(O / 'capture-plan.json', [dict(height=h, state=s) for h in (720, 1080) for s in STATES])
prior = L / 'Automation/Evidence/RockMain583/terminal/shipping/720/phase-108.json'
try:
    metrics(json.loads(prior.read_text('utf-16'))['presentationMetrics'])
except AssertionError:
    negative = True
else:
    raise AssertionError('Prior rock receipt accepted for hood')
write(O / 'workflow-tests.json', dict(passed=True, inputHashes=q['inputs'], pythonSyntaxPassed=True, wrongComponentReceiptRejected=negative, nativeVerificationSHA256=sha(E / 'native-verification.json')))
write(O / 'audit-negative.json', dict(passed=True, sourceHashes=q['sourceHashes'], wrongComponentReceiptRejected=negative))
write(O / 'cpu.json', dict(read(E / 'native-verification.json'), sourceHashes=q['sourceHashes']))
p = E / 'progress.json'
value = read(p)
value.update(status='native-accepted-ordinary-comparison-prepared', runtimeChanged=True, next='ordinary720 visual benefit gate; 1080 and desktop only if accepted', blockingCondition=None, noProgressTurns=0, lastCheckedUtc=datetime.now(timezone.utc).isoformat())
write(p, value)
block = '''### MAIN588 主线恢复与普通客户端对照准备（Codex，2026-11-17）

用户要求暂不处理学校 AI，恢复 MAIN577 主目标。学校两批 WEB-ART 素材留档未安装。MAIN588 冻结候选 CPU、隔离导入及重开已通过，本轮复用这些结果，只补正常进近整船 720p 前后对照；有明确材料层次收益再做1080p并发布。只新增机头盖私有材质路径，不改几何、灯光、玩法、个人存档、Unity或冻结包；已通过的旧检查不重跑。原记录“等待原生”已更新，桌面目前仍MAIN584。证据 Hood588/native-verification.json、normal/acceptance-plan.json。作者两次尝试已用完，不追加微调任务。

'''
for p in (L / 'Docs/ArtRequests.md', L.parent / 'Starship-Interior/docs/并行开发.md'):
    before = p.read_bytes()
    md.insert_before(p, '## MAIN588 · 红隼完整机头盖', block, identity='### MAIN588 主线恢复与普通客户端对照准备')
    after = p.read_bytes()
    assert after.replace(block.replace('\n', '\r\n').encode(), b'', 1) == before
print(q['requiredChecks'])
