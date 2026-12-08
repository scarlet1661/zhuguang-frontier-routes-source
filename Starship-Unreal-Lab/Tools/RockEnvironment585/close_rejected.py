"""Close the inspected 720p no-benefit candidate; never install it."""
import hashlib
import json
import statistics
import sys
from pathlib import Path

sys.dont_write_bytecode = True
L = Path(__file__).resolve().parents[2]
E = L / 'Automation/Evidence/RockEnvironment585'
sys.path.insert(0, str(L / 'Tools'))
from Workflow import shared_markdown as md


def read(p):
    raw = p.read_bytes()
    return json.loads(raw.decode('utf-16' if raw.startswith(b'\xff\xfe') else 'utf-8-sig'))


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def write(p, value):
    p.write_bytes((json.dumps(value, ensure_ascii=False, indent=2) + '\n').encode('utf-8'))


def main():
    client = E / 'normal/client720.json'
    result = read(client)
    assert result['passed'] and result['pid'] is None and result['normalEntry']
    assert all(result['environmentChecks'].values())
    assert not result['personalSaveAccessed'] and not result['osInput'] and result['nativeWindows'] == 0
    assert not (E / 'normal/client1080.json').exists()
    metrics = read(E / 'terminal/shipping/720/phase-108.json')['presentationMetrics']
    images = []
    for state in ('near-exterior-before', 'near-exterior-after'):
        path = E / f'terminal/shipping/720/{state}.png'
        images.append(dict(height=720, state=state, path=str(path), sha256=sha(path), sourceReceipt=str(client)))
    findings = [
        'Ordinary 720p same-pose originals directly inspected: only the cropped upper-edge C00 patch visibly changes; most is at/behind the F1-F3 tab band.',
        'No clear improvement to the normal-view overall rock impression. Do not count temporal shading differences on the protected mother rock as a candidate benefit.',
        'All 22 selected runtime bindings/scalars and the 61 original environment/query pairs passed; the other 21 selected instances are not visually proved by this view.'
    ]
    visual = dict(task='MAIN586', inspected=True, visualAccepted=False, status='rejected-no-clear-normal-view-benefit',
        sha256=result['sha256'], images=images, findings=findings,
        frameTiming={s['file']: dict(samples=len(s['frameDeltasMs']), medianMs=statistics.median(s['frameDeltasMs']), maximumMs=max(s['frameDeltasMs'])) for s in metrics['samples']},
        timingLimit='Short stationary frame-delta samples, not an isolated GPU cost benchmark.',
        stop='No 1080p repeat and no installation. Physical tiling is contract-defined; no arbitrary second tuning attempt.',
        personalSaveAccessed=False)
    write(E / 'visual-observations.json', visual)
    write(E / 'originals-for-claude.json', dict(task='MAIN586', visualAccepted=False, executableSHA256=result['sha256'], images=images))

    rel = 'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/WayfarerBeltEnvironment.cpp'
    source, backup = L / rel, E / 'release-before' / rel
    before = 'b3270398071dc8d60131bac165bc8a4f66e167558f0cf78df9d24aebd31b750e'
    candidate = '8e9f6fb37229a9300e9302a909eeb7847000ade2cdc96baff449ca0ee4be8461'
    assert sha(backup) == before
    assert sha(source) in (candidate, before), 'Concurrent runtime change: do not overwrite'
    if sha(source) == candidate:
        source.write_bytes(backup.read_bytes())
    assert sha(source) == before
    desktop = read(L / 'Automation/Evidence/RockMain583/desktop-installation.json')
    assert sha(Path(desktop['executable'])) == desktop['executableSha256']
    write(E / 'production-rollback.json', dict(restored=True, path=str(source), sha256=sha(source), backup=str(backup),
        installed=False, desktopVersion=584, desktopExeSHA256=desktop['executableSha256'], personalSaveAccessed=False))

    review = dict(task='MAIN586', authorTask='MAIN585', parentGoal='MAIN577', status='closed-not-installed',
        packageSHA256='749c95cc4cd4251324cb81d4c89677bfd52b1ea4ded1d97a447e6b658fcb70fe',
        authorReworkRequired=False, CPUandNativeBindingsPassed=True, visualAccepted=False,
        reason=findings, images=images, runtimeChecks=result['environmentChecks'],
        skipped=['1080p because 720p lacked clear benefit', 'installation', 'unaffected UI/economy/repair/navigation checks'],
        productionSourceRestored=True, desktopVersion=584, authorFrozenFlagsUnchanged=True,
        personalSaveAccessed=False, broadGoalComplete=False,
        claude='Retain this frozen mapping as optional reference. No rerender, repack, tiny RockB/Boulder substitute, or arbitrary tiling tweak. Await a separately scoped useful surface task.')
    write(L / 'Docs/ArtContracts/ART-WORLD-14-environment-main586-review.json', review)
    prep = read(E / 'preparation.json')
    prep.update(status='closed-visual-no-benefit', installed=False, unrealVerified=True, gpuVerified=False,
        visualRunCompleted=True, productionSourceUnchanged=True, gameBuildRequired=False, liveHandle=None, noProgressTurns=0,
        currentGoalTurn='progress: actual 720p native checks passed; inspected pair rejected for low benefit; runtime selector restored',
        next='Current environment reuse scope closed. Reassess an unworked normal-view surface before any new author task.')
    write(E / 'preparation.json', prep)
    block = '''MAIN586 收口 N586-01：已修复观察器 GetStaticMesh 的 UE5.8 指针类型编译错误，失败日志保留。普通候选 b02201ac 的720p同位两图已审：22项私有绑定/物理尺度、61项原query及其它资产保护通过，自然到达正常；但唯一可见C00只在画面上缘和页签后，正常视距无明确整体收益。按停止条件拒装，不拍1080、不任意调尺度重试。生产 WayfarerBeltEnvironment.cpp 已按本轮备份恢复 b3270398；桌面MAIN584/25afa024保持并核对，个人档未访问，Unity/作者冻结包不动。

原图及SHA：RockEnvironment585/originals-for-claude.json；回执：ArtContracts/ART-WORLD-14-environment-main586-review.json。CPU/绑定通过不等于画面通过，21个未露出实例没有全角度视觉结论。Claude无需返修、重渲、重包，也不另做低价值RockB/Boulder小块。MAIN577整体目标仍未完成；下一范围先依据未收口的正常游玩可见问题确定。

'''
    for path in (L / 'Docs/ArtRequests.md', L.parent / 'Starship-Interior/docs/并行开发.md'):
        md.insert_before(path, '## MAIN585 · 环境岩体复用已验材质', block, identity='MAIN586 收口 N586-01：')
    path = L / 'Docs/美术资源与优化清单.md'
    raw = path.read_bytes()
    old = 'MAIN585只复用已验两类材质到22环境实例，零新资源，作者映射/CPU待交；39个其它实例和已验单件不动。整体目标仍在推进'
    new = 'MAIN585映射749c95cc已交；MAIN586普通720两图/22绑定/61query通过，但正常视距收益不足拒装，原选择器已恢复，不追加1080/重渲；39其它实例和已验单件不动。整体目标仍在推进'
    assert raw.count(old.encode()) == 1
    md.atomic_write(path, raw.replace(old.encode(), new.encode(), 1), expected=raw)
    print({'status': 'rejected-no-benefit', 'runtimeRestored': True, 'desktop': 584, 'images': 2})


if __name__ == '__main__':
    main()
