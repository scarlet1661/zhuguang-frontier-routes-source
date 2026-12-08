"""Close the no-benefit hull trial and record the accepted equipment release."""
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.dont_write_bytecode = True
L = Path(__file__).resolve().parents[2]
E = L / 'Automation/Evidence/Surface577'
A = L.parent / 'Starship-Interior'
sys.path[:0] = [str(L / 'Tools'), str(L / 'Tools/Workflow')]
from Workflow import handoff, shared_markdown as md

read = lambda p: json.loads(p.read_bytes())
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()


def write(p, value):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes((json.dumps(value, ensure_ascii=False, indent=2) + '\n').encode())


package = handoff.ART / 'ART-K01-01-exterior-refinement-v1/candidate-hard-surface-p1'
identity = '9e3cdc8368a0a094b941b4c7311a4968bb8faf54433fbbdb08532e413440e5d7'
entries = handoff.verify(package, identity)
contract = read(L / 'Docs/ArtContracts/ART-K01-01-hard-surface-main577.json')
for source in contract['sources'][:2]:
    assert sha(Path(source['path'])) == source['sha256']
before = np.array(Image.open(package / 'views/K01HS_engOblique_before_720.png').convert('RGB'), dtype=np.int16)
counts = {}
for key, name, expected in [('attempt1', 'attempt1_after', 72), ('attempt2', 'after', 98)]:
    after = np.array(Image.open(package / f'views/K01HS_engOblique_{name}_720.png').convert('RGB'), dtype=np.int16)
    assert before.shape == after.shape == (720, 1280, 3)
    counts[key] = int((np.abs(after - before).max(axis=2) > 6).sum())
    assert counts[key] == expected, (key, counts[key], expected)
admission = dict(package=str(package), sha256sums=identity, files=len(entries)+1,
                 identityPassed=True, independentCpuImageDifference=counts,
                 currentSourceAndInstalledMeshUnchanged=True,
                 directlyViewed=['before', 'attempt2-after'], geometryRechecked=False,
                 nativeImportRun=False, newGpuRun=False,
                 decision='No clear normal whole-ship benefit. Two attempts exhausted: stop, do not install.')
write(E / 'hull-stop-review.json', admission)
receipt = L / 'Docs/ArtContracts/ART-K01-01-hard-surface-main577-review.json'
write(receipt, dict(package=str(package), packageSha256sums=identity,
                   status='Frozen identity/CPU image review passed; visual benefit insufficient; stopped without native import',
                   allowedNext='MAIN577 stage 3 pad supports under the separate contract; no third hull/rock attempt',
                   installed=False, unrealVerified=False, gpuVerified=False,
                   blockingAuthorRepairs=[], evidence=str(E / 'hull-stop-review.json'),
                   scopeDecision='No interior recut authorised for another attempt this round. The original geometry clause did not prohibit interior new edges; inability to recut is not an established contract restriction. The inward envelope and protected boundaries remain mandatory.',
                   backup='Read-only shoulder report received: intentional hard facets and shared material boundary; no modification approved. No new native diagnosis claimed.'))
handoff.record(package, identity, receipt=receipt)

installed = read(E / 'desktop-installation-r2.json')
assert installed['version'] == 577 and installed['revision'] == 'r2'
assert sha(Path(installed['executable'])) == installed['executableSha256']
assert read(E / 'normal-r2/acceptance-verified.json')['passed']
assert read(E / 'production-install-r2.json')['installed']
receipt = L / 'Docs/ArtContracts/ART-WORLD-11-connections-main577-review.json'
r = read(receipt)
r.update(status='Accepted and installed; ordinary MAIN577 r2 desktop published', installed=True,
         decision='Two equipment visual skins installed, old query/collision retained. Original mother rock retained.',
         allowedNext='MAIN577 stage 3 pad supports; no equipment re-render or repackage',
         authorNext='Read final ordinary originals by SHA; no author repair required.',
         evidence=str(E / 'originals-equipment-for-claude.json'),
         productionReceipt=str(E / 'production-install-r2.json'),
         desktopReceipt=str(E / 'desktop-installation-r2.json'))
r['scope']['pendingFinalRelease'] = False
write(receipt, r)
handoff.record(Path(r['package']), r['packageSha256sums'], receipt=receipt)

block = '''MAIN577 工程补充 N577-08：设备独立版MAIN577 r2（e0a0e33b）已通过普通720/1080同位前后四张实拍、自然北辰→砾环航路与原query保持，并安装两件私有网格和两行visualAsset。母岩保持MAIN576原件。桌面程序按既有白名单更新；快捷方式字节、目标与原存档参数不变，个人档未访问。原图与SHA见Surface577/originals-equipment-for-claude.json，发布和回退见normal-r2/installed.json及production-r2-before。两个客户端已退出，不声称完整性能测试。

红隼candidate-hard-surface-p1（9e3cdc83）已核全包身份，独立重算两张CPU差异72/98像素，并直接审阅正常尺寸前后图。采纳“两试无明确收益即停止”，不原生导入、不实拍、不安装；现装网格SHA保持。动力肩备用为来源推断，未做本轮原生证明，不修改已验折面或共享材质。原契约未禁止域内新增边线，不能把“不准重切”作为已证实限制；但本轮不追加第三试或扩大范围，无作者返修/重包。

已先在聊天给出第三阶段提示词：只补中央泊位板两侧到母岩的低矮基座，依ART-WORLD-14-pad-supports-main577.json；备用只读核正常可见的尺度接点，不出小装饰。母岩/船壳质感目标尚未达成，保留明确限制，整体MAIN577继续；旧源、Unity和冻结包不动。
'''
for p in (L / 'Docs/ArtRequests.md', A / 'docs/并行开发.md'):
    md.insert_before(p, '## MAIN576 · 砾环大型母岩已验收并更新桌面（Codex，2026-11-15）', block,
                     identity='MAIN577 工程补充 N577-08：')
p = L / 'Docs/美术资源与优化清单.md'
raw = p.read_bytes()
s = raw.decode('utf8').replace('设备接合已通过，待设备独立发布', '设备接合普通两档实拍通过，MAIN577 r2桌面已发布')
s = s.replace('N577-04已发完整契约，source-hard-surface-p1已开工；局部向内≤4cm且需实际邻件核对',
              'candidate-hard-surface-p1两试正常尺度无明确收益，停止不装、不导入；现装保持，不追加第三试')
s = s.replace('包括中央泊位与母岩3.17–3.85m间隙的真实短支座，不能以遮挡代替接触',
              '中央泊位与母岩3.17–3.85m间隙转低矮两侧基座，第三阶段契约已发；不能以遮挡代替接触')
md.atomic_write(p, md.crlf(s), expected=raw)
print(json.dumps(dict(hull=admission, desktopVersion=577, revision='r2'), ensure_ascii=False))
