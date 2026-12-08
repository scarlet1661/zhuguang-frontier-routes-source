"""Accept the author's explicit no-gain stop; no import or game build."""
import hashlib
import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True
L = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(L / 'Tools'))
from Workflow import shared_markdown as md


def ref(p):
    return {'path': str(p), 'sha256': hashlib.sha256(p.read_bytes()).hexdigest()}


def write(p, value):
    p.write_bytes((json.dumps(value, ensure_ascii=False, indent=2) + '\n').encode())


def main():
    e = L / 'Automation/Evidence/CockpitSurface587'
    root = L.parent / 'Starship-Interior/artifacts/gameplay-art/ART-K01-01-exterior-refinement-v1'
    handoff = root / 'handoff-main587-nose-surface.json'
    h = json.loads(handoff.read_text('utf-8-sig'))
    assert h['status'] == 'stopped-before-packaging' and h['deliver']['candidate'] is None
    assert not (root / 'candidate-nose-surface-p5').exists()
    contract = L / 'Docs/ArtContracts/ART-K01-01-nose-surface-main587.json'
    q = json.loads(contract.read_text('utf-8-sig'))
    assert ref(contract)['sha256'].startswith(h['contract']['sha256Prefix'])
    for row in q['parts']:
        assert ref(Path(row['native']['path']))['sha256'] == row['native']['sha256']
    for image in q['baselineImages']:
        assert ref(Path(image['path']))['sha256'] == image['sha256']
    receipt = L / 'Docs/ArtContracts/ART-K01-01-nose-surface-main587-review.json'
    evidence = [root / h['deliver']['report']] + [root / x for x in h['deliver']['evidence']]
    review = dict(task='MAIN587', parentGoal='MAIN577', status='closed-no-gain-not-installed',
        handoff=ref(handoff), contract=ref(contract), evidence=[ref(p) for p in evidence],
        reviewedImages=[ref(root / 'source-nose-surface-p5/stop-evidence' / n) for n in
            ('N5_before_720.png', 'N5_attempt2_720.png')],
        conclusion='Accept the explicit stop after two author attempts. The normal-size pair adds a narrow grey edge, not a clear manufactured surface. Nothing to import, rerender or package.',
        sourceScopeFinding='The original XYZ cutoff split the two light corner panels and excluded the larger complete hood in part_02463. Subsequent scope must follow complete physical surface boundaries.',
        overlapObservation='365 CPU first-hit IDs changed between part_02460/02461 and part_02464. Exact overlap and client flicker are unverified; do not delete faces or call this a verified runtime defect.',
        backup='No demonstrated visible frame/seal join defect; keep the accepted frame and glass.',
        nativeImportPerformed=False, gpuPerformed=False, installed=False, desktopVersion=584,
        personalSaveAccessed=False, unityChanged=False, frozenPackageChanged=False,
        validation='Checked author handoff/contract identity, existing native SHA for all three protected parts and two ordinary baseline images. No candidate admission or repeated source probes.',
        next='Measure the actual complete unworked hood before deciding a separate author stage. Do not retry the three exhausted nose parts.')
    assert not receipt.exists(), 'Closeout already exists: reuse it'
    write(receipt, review)
    p = e / 'progress.json'
    old = json.loads(p.read_text('utf-8-sig'))
    old.update(status='closed-no-gain-not-installed', noProgressTurns=0,
        currentGoalTurn='progress: explicit no-gain delivery reviewed and closed; original source/native protection verified',
        blockingCondition=None, recovery=None, closeout=ref(receipt),
        next=review['next'], authorLiveProcess='Not applicable: author reports completed stop, no candidate expected.')
    write(p, old)
    block = '''MAIN587 收口 N587-03：已收到 handoff-main587-nose-surface.json 的明确停止交付，两次尝试均无正常整船收益，未生成候选包。接受停止，不导入、不追加实拍、不重渲重包。CPU正常大小对照只多出细灰边，不能当制造结构改善；现装三件SHA与两档普通基线核对未变，桌面MAIN584保持。

本轮确认原选区的问题：XYZ截断拆开了两块完整角板，明显的大机头盖实际属于未纳入范围的part_02463。下一项先按完整构件量范围与可见性，不再修改本轮已耗尽两次的02460/461/462。作者所报365像素first-hit变化只列疑似重合观察，未独立证明精确穿插或客户端闪烁；窗框接合没有证实缺陷，保持已验件。

回执ArtContracts/ART-K01-01-nose-surface-main587-review.json；CockpitSurface587/progress.json已解除“等包”阻塞、记为无收益收口。MAIN577整体目标未完成，当前原生/GPU/安装均未执行，个人档未访问、Unity/冻结包不变。

'''
    for p in (L / 'Docs/ArtRequests.md', L.parent / 'Starship-Interior/docs/并行开发.md'):
        md.insert_before(p, '## MAIN586 · 环境岩体复用普通验收', block, identity='MAIN587 收口 N587-03：')
    p = L / 'Docs/美术资源与优化清单.md'
    raw = p.read_bytes()
    before = 'MAIN587新范围为未处理船首02460/461/462的638面UV/材料，零几何，源/原图/保护范围齐全，待作者；整体目标未完成'
    after = 'MAIN587船首02460/461/462两次作者尝试无正常收益，已停止且无候选，不导入/重渲；原选区切断完整角板且漏掉大机头盖02463，下一步先量完整构件再定范围；整体目标未完成'
    assert raw.count(before.encode()) == 1
    md.atomic_write(p, raw.replace(before.encode(), after.encode(), 1), expected=raw)
    print(json.dumps({'status': review['status'], 'review': ref(receipt)}, ensure_ascii=False))


if __name__ == '__main__':
    main()
