"""Record the newly read material ownership without inventing a visual pass."""
import hashlib
import json
import sys
from pathlib import Path

sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];E=L/'Automation/Evidence/Surface577'
sys.path[:0]=[str(L/'Tools'),str(L/'Tools/Workflow')]
from Workflow import shared_markdown as md
read=lambda p:json.loads(p.read_bytes())
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()

r=read(E/'material-roles-native/read.json')
assert r['nativeExecuted'] and r['readOnly'] and not r['assetsSaved']
assert read(E/'material-roles-native/protection.json')['productionUnchanged']
assert all(sha(L/name)==value for name,value in r['sourceHashes'].items())
by={Path(x['path']).name:x for x in r['materials']}
assert abs(by['MI_mat_0203']['scalars']['Metallic'])<1e-6
assert abs(by['MI_mat_0203']['scalars']['Roughness']-.84)<1e-6
assert abs(by['MI_mat_0230']['scalars']['Roughness']-.9)<1e-6
assert abs(by['MI_mat_0238']['scalars']['Metallic']-.9)<1e-6
assert by['MI_mat_0244']['inputs']['ROUGHNESS']['type']=='MaterialExpressionOneMinus'
assert by['M_Glass_TwoSided']['blend']=='<BlendMode.BLEND_TRANSLUCENT: 2>'
report=dict(task='MAIN577',source=str(E/'material-roles-native/read.json'),sourceSHA=sha(E/'material-roles-native/read.json'),
    nativeBindingsRead=True,gpuRerun=False,materialChanged=False,lightingChanged=False,
    conclusions=[
        'Canopy seal mat_0203: nonmetal, roughness .84; seals mat_0230: nonmetal .90. TrimSteel mat_0238: metallic .90, roughness .35. These assets do not all use the same smooth plastic response.',
        'Nozzle mat_0244 scalar Roughness=1 is NOT its final roughness: the installed textured parent drives Roughness with a OneMinus node and reads linear MetallicGlossMap. Do not reduce that scalar as a blind correction.',
        'Shared M_Glass_TwoSided is translucent/two-sided. Three K01 canopy meshes bind MI_mat_0192/0193; their complete inherited graph/runtime overrides were not traced in this read, so no claim of complete glass appearance acceptance.',
        'No import/binding defect established by this focused read. Leave shared instances and lighting unchanged; MAIN407 negative skylight/reflection experiment is historical only, not current whole-scene validation.'],
    remaining='Normal-view surface quality remains incomplete; material parameter separation alone does not prove appearance. No third rock/hull attempt. Wait for the independently scoped pad-support candidate, then native/visual acceptance of its new risks.',
    personalSaveAccessed=False)
out=E/'material-scope-review.json';assert not out.exists();out.write_bytes((json.dumps(report,ensure_ascii=False,indent=2)+'\n').encode())

status='''**当前有效状态（N577-09，2026-11-16）**：桌面已为MAIN577 r2，设备接合通过并安装；母岩两次贴图与红隼两次细化均无足够收益，停止不装。当前作者任务为第三阶段两侧泊位基座（ART-WORLD-14-pad-supports-main577.json，3f1fbd8a）及只读尺度备用；候选尚未出现。下方N577-01～08为按时序保留的过程记录，早期“未交/待发”不代表现状。整体六方向目标未完成。

'''
block='''MAIN577 工程补充 N577-09：等待第三阶段候选期间，只做了一次普通权限、无窗口NullRHI材料读取。密封条mat_0203为非金属/粗糙度0.84，Seals为非金属/0.90，TrimSteel为金属度0.90/粗糙度0.35；已装参数本身有明确区分。喷口mat_0244的标量Roughness=1不是最终粗糙度，父材质用OneMinus处理线性MetallicGlossMap，不能据单个标量误调。五网格槽位与相关21资产身份已核，宿主临时复制按SHA撤回，正式资源不变。

共享双面玻璃为半透明；红隼三块窗仍绑定MI_mat_0192/0193。本次未遍历其完整继承图或当前运行时覆盖，未新增GPU画面，不称玻璃观感通过。既有MAIN407压暗天光/关闭反射实验没有确证收益，不重跑、不改曝光。证据Surface577/material-roles-native及material-scope-review.json。源码身份不足以替代画面目标；母岩/船壳质感限制继续保留，不把参数核对记成整体完成。
'''
for p in (L/'Docs/ArtRequests.md',L.parent/'Starship-Interior/docs/并行开发.md'):
    raw=p.read_bytes();text=raw.decode('utf8');heading=text.splitlines()[0]+'\r\n\r\n'
    assert text.startswith(heading) and '**当前有效状态（N577-09' not in text
    md.atomic_write(p,md.crlf(heading+status+text[len(heading):]),expected=raw)
    md.insert_before(p,'## MAIN576 · 砾环大型母岩已验收并更新桌面（Codex，2026-11-15）',block,identity='MAIN577 工程补充 N577-09：')
p=L/'Docs/美术资源与优化清单.md';raw=p.read_bytes();s=raw.decode('utf8')
old='先区分材质、法线与渲染问题；不靠增曝光、均匀高光或加雾掩盖模型；只复测新风险，合格后桌面发布'
new='母岩DF黑斑沿用已验修复；N577-09原生读取确认密封/裸金属参数不同，未发现可直接修的绑定错误，未改光照。完整玻璃/正常观感尚未验，不以参数正确记成完成'
assert old in s
md.atomic_write(p,md.crlf(s.replace(old,new,1)),expected=raw)
print('Material roles and scope limits recorded; current status now precedes the historical MAIN577 notes.')
