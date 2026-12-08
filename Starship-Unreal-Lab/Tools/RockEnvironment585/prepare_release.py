"""MAIN586 ordinary environment reuse comparison; no new content assets."""
import ast
import importlib
import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True
L = Path(__file__).resolve().parents[2]
E = L / 'Automation/Evidence/RockEnvironment585'
O = E / 'normal'
sys.path.insert(0, str(L / 'Tools'))
from Workflow import plan, shared_markdown as md
from RockEnvironment585.check_scope import read, sha
from RockEnvironment585.check_frames import metrics, STATES


def write(p, d):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes((json.dumps(d, ensure_ascii=False, indent=2) + '\n').encode())


def edit(p, changes):
    raw = p.read_bytes()
    text = raw.decode().replace('\r\n', '\n')
    backup = E / 'release-before' / p.relative_to(L)
    assert not backup.exists(), backup
    for old, new in changes:
        assert text.count(old) == 1, (p, old)
        text = text.replace(old, new, 1)
    if p.suffix == '.py':
        ast.parse(text)
    backup.parent.mkdir(parents=True, exist_ok=True)
    backup.write_bytes(raw)
    p.write_bytes(text.encode())
    return p.relative_to(L).as_posix()


def main():
    assert not O.exists()
    package = read(E / 'package-review.json')
    assert package['passed'] and package['packageSHA256SUMS'] == '749c95cc4cd4251324cb81d4c89677bfd52b1ea4ded1d97a447e6b658fcb70fe'
    prep = read(E / 'preparation.json')
    p = Path(prep['source']['path'])
    assert sha(p) == prep['source']['sha256']
    assert sha(prep['prepared']['path']) == prep['prepared']['sha256']
    baseline = p.read_text('utf8')
    candidate = Path(prep['prepared']['path']).read_text('utf8')
    paths = [edit(p, [(baseline, candidate)])]
    pin = {paths[0].lower(): sha(p)}
    r = p.parent
    audit = r / 'WayfarerEnvironment585Audit.inl'
    assert not audit.exists()
    audit.write_bytes((L / 'Tools/RockEnvironment585/observer.inl').read_bytes())
    paths.append(audit.relative_to(L).as_posix())
    p = r / 'WayfarerPackageAudit.cpp'
    anchor = '#include "WayfarerRockMain583Audit.inl"'
    branch = '    if(Phase==108&&FParse::Param(FCommandLine::Get(),TEXT("WayfarerRockMain583")))'
    paths.append(edit(p, [(anchor, anchor + '\n#include "WayfarerEnvironment585Audit.inl"'),
        (branch, '    if(Phase==108&&FParse::Param(FCommandLine::Get(),TEXT("WayfarerEnvironment585"))){if(auto Result=RockEnvironment585(R,*Person)){PresentationMetrics=Result;Check(TEXT("ordinary environment reuse22"),B(Result,"passed"));Finish(R);}return;}\n' + branch)]))
    p = L / 'Tools/Session370/capture.py'
    paths.append(edit(p, [
        ('        if phase==108 and r.get("baseVersion")==584:',
         '        if phase==108 and r.get("baseVersion")==586:\n            from RockEnvironment585.check_frames import metrics\n            metrics(p)\n        elif phase==108 and r.get("baseVersion")==584:'),
        ('def campaign_flags(version):', 'def campaign_flags(version):\n    if version==586:return ["-WayfarerEnvironment585"]'),
        ('        normal_roots = {', '        normal_roots = {\n            (LAB/"Automation/Evidence/RockEnvironment585/normal").resolve(): (586,"RockEnvironment585"),'),
        ('569,570,571,576,577,578,580,581,582,584) else {125',
         '569,570,571,576,577,578,580,581,582,584,586) else {125')]))
    p = L / 'Tools/Workflow/plan.py'
    anchor = '    # MAIN584: exact single RockMain UV/private material; original query retained.'
    paths.append(edit(p, [(anchor, '    # MAIN586: exact visual-only reuse22; original environment query/transform/context code kept.\n    environment586=' + repr(pin) + "\n    if path in environment586 and digest(LAB/str(name))==environment586[path]: return 'visual'\n" + anchor)]))
    importlib.reload(plan)
    paths += [x.relative_to(L).as_posix() for x in (L / 'Tools/RockEnvironment585').glob('*') if x.suffix in ('.py', '.inl')]
    q = plan.create(sorted(set(paths)), task='MAIN586', publish=True, impacts=['visual'], surfaces=1,
        baseline='Automation/Evidence/RockMain583/normal/static.json',
        scope_review='Reuse two already-native-verified private meshes/materials on exactly22 environment instances, with only per-instance3m/7.5m scalar changes. No new assets, geometry, query, transforms, context/LOD/light changes. Actual ordinary runtime checks61 query/visual pairs and22 material values. Same natural hub-mine route and approach pair per resolution. Author proves only C00 visible here; do not infer21 unseen visual results.720 no clear gain stops1080 and installation. Unchanged UI/economy/repair checks reused.')
    assert not q['fullRegression']
    write(O / 'acceptance-plan.json', q)
    write(O / 'capture-plan.json', [dict(height=h, state=s) for h in (720, 1080) for s in STATES])
    b = (L / 'Automation/Evidence/RockMain583/terminal/shipping/720/phase-108.json').read_bytes()
    old = json.loads(b.decode('utf-16'))['presentationMetrics']
    try:
        metrics(old)
    except AssertionError:
        negative = True
    else:
        raise AssertionError('Old single-rock receipt accepted')
    write(O / 'workflow-tests.json', dict(passed=True, inputHashes=q['inputs'],
        pythonSyntaxPassed=True, oldSingleRockReceiptRejected=negative, packageReviewSHA256=sha(E / 'package-review.json')))
    write(O / 'audit-negative.json', dict(passed=True, sourceHashes=q['sourceHashes'], oldSingleRockReceiptRejected=negative))
    # focused-native will use actual ordinary client assertions, not this CPU table check.
    write(E / 'release-integration.json', dict(task='MAIN586', paths=paths, newAssets=0,
        desktopInstalled=False, previousDesktop='MAIN584', focusedNativeReceipt='actual client720.json after completion'))
    previous = dict(prep.get('blockingAudit', {}))
    prep.update(status='candidate-accepted-building586', previousBlockedAudit=previous,
        noProgressTurns=0, currentGoalTurn='progress: frozen MAIN585 accepted; prepared runtime integrated for ordinary586 comparison',
        packageReview=str(E / 'package-review.json'), installed=False, gpuVerified=False)
    write(E / 'preparation.json', prep)
    block = '''## MAIN586 · 环境岩体复用普通验收（Codex，2026-11-16）

MAIN585候选749c95cc已交（18内容+清单=19文件），22实例映射/已验资源SHA通过，原阻塞解除。无需原生重导旧资源；仅把14个RockC和8个RockMain可见层换为已验私有网格，并在组件创建时写两项3m/7.5m平铺参数。原类型白名单、Placed query、变换、LOD、上下文显隐、39其它实例和已验站点不变。工程候选MAIN586，桌面仍MAIN584。

作者明确：本机位只有C00露出，D03被母岩挡，其余20出画；CPU受光面约比实拍亮一倍。先普通720同位前后两图，无明显收益就停止、不拍1080也不装；有收益才追加1080同一对。运行时核对全部61配对、22私有材质/尺度及保护资产，不将CPU或单视角写成全角度通过。备用D10等顶边少量像素价值低，当前不再派零碎单岩制作。

证据RockEnvironment585/normal；既有源/单件检查复用，不重跑星图、经济、维修。作者无返修重渲重包；个人档/Unity/冻结包不动，客户端无OS窗口/输入。通过后才安装，否则恢复本次选择器并保留失败证据。
'''
    for file in (L / 'Docs/ArtRequests.md', L.parent / 'Starship-Interior/docs/并行开发.md'):
        md.insert_before(file, '## MAIN585 · 环境岩体复用已验材质', block, identity='## MAIN586 · 环境岩体复用普通验收')
    print(q['requiredChecks'])


if __name__ == '__main__':
    main()
