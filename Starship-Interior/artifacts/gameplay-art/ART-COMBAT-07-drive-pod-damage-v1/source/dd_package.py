# ART-COMBAT-07 (Claude): freezes the drive-pod exterior damage candidate into staging-p0 - the decal texture set, the engineering field sheet
# (drive-breach-decal.json), damage.json / probe.json / decal-texture.json, the new renders (1080p all four states; 720p only the two damaged
# states - the 720p undamaged frames are ART-FLIGHT-03's boost renders, referenced, after a pixel check), three boards, dd-damage.md, README,
# source and SHA256SUMS - then verifies. Refuses if a check fails, an input moved, or staging-p0 already exists.
# Usage: python dd_package.py <游戏 root> <package dir>
import sys, os, json, shutil, hashlib, time
import numpy as np
from PIL import Image
ROOT, K = sys.argv[1:3]; W = os.path.join(K, 'work'); SRC = os.path.join(K, 'source'); PKG = os.path.join(K, 'staging-p0')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
rp = lambda rel: os.path.join(ROOT, *rel.split('/'))
GA = 'Starship-Interior/artifacts/gameplay-art/'
INPUTS = [GA + 'ART-COMBAT-01-visual-integration-v1/staging-p1/blend/C01_encounter_preview.blend', GA + 'ART-COMBAT-06-drive-repair-v1/staging-p0/SHA256SUMS.txt',
          GA + 'ART-COMBAT-06-drive-repair-v1/staging-p0/data/pod.json', GA + 'ART-FLIGHT-03-twin-drive-plume-v1/staging-p0/SHA256SUMS.txt',
          GA + 'ART-FLIGHT-03-twin-drive-plume-v1/staging-p0/renders/chase-boost.png', GA + 'ART-FLIGHT-03-twin-drive-plume-v1/staging-p0/renders/rearside-boost.png',
          GA + 'ART-GP-008-combat-feedback-v1/staging-p1/effects.json', GA + 'ART-GP-008-combat-feedback-v1/staging-p1/textures/standard/T_GP008_thrust.png',
          'Starship-Unreal-Lab/Docs/ArtRequests.md', 'Starship-Unreal-Lab/Docs/文案评审/玩家界面文案必读.md',
          'Starship-Unreal-Lab/Plugins/WayfarerRuntime/Source/WayfarerRuntime/Public/WayfarerPursuit.h']
FP = {rel: sha(rp(rel)) for rel in INPUTS}
D = json.load(open(os.path.join(W, 'data', 'damage.json'), encoding='utf-8')); TX = json.load(open(os.path.join(W, 'data', 'decal-texture.json'), encoding='utf-8'))
C, H, Tg = D['clearances'], D['decal'], D['decalTargets']
# ---------------------------------------------------------------- checks
L = lambda p: np.asarray(Image.open(p).convert('RGB'), np.int16)
SAME = {}
for cam in ('chase', 'rearside'):
    a = L(os.path.join(W, 'renders', '%s-intact-720.png' % cam)); b = L(rp(GA + 'ART-FLIGHT-03-twin-drive-plume-v1/staging-p0/renders/%s-boost.png' % cam))
    c = L(os.path.join(W, 'renders', '%s-repaired-720.png' % cam)); c2 = L(os.path.join(W, 'renders', '%s-repaired-1080.png' % cam)); a2 = L(os.path.join(W, 'renders', '%s-intact-1080.png' % cam))
    SAME[cam] = {'intact720VsFlight03Boost': int(np.abs(a - b).max()), 'repaired720VsIntact720': int(np.abs(c - a).max()), 'repaired1080VsIntact1080': int(np.abs(c2 - a2).max())}
    assert all(v == 0 for v in SAME[cam].values()), (cam, SAME[cam])
    hx, hy = D['screens'][cam]['hit'][:2]
    for st, old in (('iso', 'iso_trim'), ('limited', 'lim_trim')):            # against ART-FLIGHT-03's frame of the same state: only the port nozzle changes
        d = np.abs(L(os.path.join(W, 'renders', '%s-%s-720.png' % (cam, st))) - L(rp(GA + 'ART-FLIGHT-03-twin-drive-plume-v1/staging-p0/renders/%s-%s.png' % (cam, old)))).max(axis=2)
        yy, xx = np.mgrid[0:d.shape[0], 0:d.shape[1]]; near = np.hypot(xx - hx, yy - hy) <= 60.0
        SAME[cam]['%sVsFlight03_%s' % (st, old)] = {'changedPxWithin60PxOfHit': int((d[near] > 2).sum()), 'maxDiffWithin': int(d[near].max()), 'maxDiffBeyond60Px': int(d[~near].max())}
        assert (d[near] > 2).sum() > 500 and d[~near].max() <= 8, (cam, st, SAME[cam])            # beyond 60 px only render noise (<= 8 / 255)
bc = np.asarray(Image.open(os.path.join(W, 'textures', 'T_K01_DriveBreach_BC.png')))
yy, xx = np.mgrid[0:bc.shape[0], 0:bc.shape[1]]; rr = np.hypot((xx + 0.5) / TX['pxPerCm'] - 48, (yy + 0.5) / TX['pxPerCm'] - 48)
assert bc[..., 3][rr > 46.0].max() == 0 and bc[..., 3][rr < 14.0].min() == 255, 'decal alpha: clear border, opaque hole'
assert C['decalBoxAftFaceToExitCm'] > 0 and C['holeInnerEdgeToAxisCm'] > 0 and Tg['triangles'] > 0
assert abs(C['hitToExhaustAxisCm'] - 47.975) < 0.01 and H['normalUe'] == [-1.0, 0.0, 0.0]
f1 = lambda v: '%.1f' % v; f2 = lambda v: '%.2f' % v; vec = lambda p, f=f2: '(' + ', '.join(f(x) for x in p) + ')'
HIT = H['hitUe']; BOXC = [HIT[0] - (H['aftCm'] - H['intoCm']) / 2.0, HIT[1], HIT[2]]
ENG = {'generator': 'dd_package.py', 'frame': 'UE ship-local cm (x fwd, y right, z up), K-01 as in the frozen C01 import',
       'socket': {'name': 'thrust_l_breach', 'locationUe': HIT, 'surfaceNormalUe': H['normalUe'], 'decalProjectionUe': H['projectUe'],
                  'source': 'ART-COMBAT-06 staging-p0 data/pod.json hit.pointUe (drill round cast on the frozen hull)'},
       'decal': {'boxCentreUe': BOXC, 'fullSizeCm': [H['aftCm'] + H['intoCm'], H['sizeCm'], H['sizeCm']], 'unrealDecalSizeHalfCm': [(H['aftCm'] + H['intoCm']) / 2, H['sizeCm'] / 2, H['sizeCm'] / 2],
                 'spanAlongXFromHitCm': [-H['aftCm'], H['intoCm']], 'textures': {'baseColorOpacity': 'textures/T_K01_DriveBreach_BC.png (sRGB, A = opacity)',
                 'normal': 'textures/T_K01_DriveBreach_N.png (DirectX, linear)', 'orm': 'textures/T_K01_DriveBreach_ORM.png (linear: R AO, G roughness, B metallic)'},
                 'uv': 'u = UE +Y, v = UE +Z on the fan-face plane, centre = hit; check the decal UV orientation in engine and flip in the material if needed',
                 'holeRadiusCm': TX['holeRadiusCm'], 'sootRadiusCm': TX['sootRadiusCm'], 'clearBeyondCm': TX['clearBeyondCm']},
       'glowMask': {'fanPlaneXUe': -1197.2, 'centreYZUe': HIT[1:], 'holeRadiusCm': 16.0, 'sootRadiusCm': 40.0,
                    'rule': 'fan emission x (1 - decal opacity) under the decal footprint; a DBuffer decal cannot dim emissive'},
       'clearances': C, 'targets': Tg,
       'states': [{'state': 'intact', 'name': '受击前', 'decal': False, 'port': 1.0, 'starboard': 1.0},
                  {'state': 'iso', 'name': '隔离', 'decal': True, 'port': 0.0, 'starboard': 0.0, 'note': 'port isolated (not running), starboard running trimmed to 0'},
                  {'state': 'limited', 'name': '旁路限功', 'decal': True, 'glowMask': True, 'port': 0.6942, 'starboard': 0.6942},
                  {'state': 'repaired', 'name': '回港彻修', 'decal': False, 'port': 1.0, 'starboard': 1.0}],
       'mirror': {'thrust_r_breach': [HIT[0], -HIT[1], HIT[2]], 'note': 'only if a starboard hit uses the same anchor; flip u'},
       'fieldGaps': ['a persistent per-side breach flag: set on the hit, kept through isolation and bypass, cleared by the shipyard full repair (FTwinDrive has only Port / Starboard output and ImpactAge; FFieldPatch is a resettable practice profile)',
                     'the breach anchor on the mesh (hit point + normal, or the fixed socket thrust_l_breach); FIncoming::ContactLocal is the ellipsoid contact ~(-1230.0, -471.7, 125.9), 32.8 cm aft of the fan face in open air',
                     'fan glow material: per-side output scalar (ART-FLIGHT-03) and the breach mask above',
                     'a full-repair-complete event that turns the decal and the mask off'],
       'notInScope': 'prices, repair rules, collision, venting / spark effects'}
json.dump(ENG, open(os.path.join(W, 'data', 'drive-breach-decal.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
REF = {cam: GA + 'ART-FLIGHT-03-twin-drive-plume-v1/staging-p0/renders/%s-boost.png' % cam for cam in ('chase', 'rearside')}
md = ['# 红隼推进舱外伤（ART-COMBAT-07 · staging-p0 候选）', '',
      '依据 ArtRequests MAIN330「给 Claude 的下一项」。复用 ART-COMBAT-06 的左推真实命中点与冻结 C01 场景里的红隼现装外壳；尾焰、风扇发光、机位、曝光和光照沿用 ART-FLIGHT-03 `fp_render.py`（逐字保留）。没有改 Unreal、玩法、碰撞或存档；ART-FLIGHT-03、ART-COMBAT-06 保持冻结。', '',
      '## 四个状态（同机位、同光照）', '',
      '| 状态 | 左推 / 右推 | 船外看到 | 贴花 | 风扇发光遮罩 |', '|---|---|---|---|---|',
      '| 受击前 | 100 % / 100 % | 双侧满推，外壳完好 | 关 | 关 |',
      '| 隔离 | 0 %（隔离，不转）/ 0 %（配平，怠速微光） | 左喷口熄灭，风扇上缘烧黑的破口与喇叭上壁烟熏 | 开 | — |',
      '| 旁路限功（临修） | 69 % / 69 % | 两侧尾焰都亮，左风扇亮环顶部一块黑缺口：推进恢复了，破口还在 | 开 | 开 |',
      '| 回港彻修 | 100 % / 100 % | 与受击前相同，外壳复原 | 关 | 关 |', '',
      '- 状态取 ART-COMBAT-06 分支 A（配平）：隔离 = P2，限功 = P3。',
      '- 720p 的「受击前」「回港彻修」与 ART-FLIGHT-03 `renders/chase-boost.png`、`renders/rearside-boost.png` 逐像素相同（最大差 0），本包直接引用原图，不重复收录；1080p 四个状态都新出。',
      '- 对照图板：`dd-01-追尾.png`、`dd-02-侧后.png`（四态 + 左喷口放大 3 倍，同一帧裁切）。无标注原图在 `renders/`。', '',
      '## 命中点、法线、贴花与喷口净距（UE 船体系 cm）', '',
      '- **命中点** %s，左推风扇面上缘，离排气轴 %s cm（正上方偏外 1.8 cm）。来自 ART-COMBAT-06 `data/pod.json`。挂点提案 `thrust_l_breach`。' % (vec(HIT), f1(C['hitToExhaustAxisCm'])),
      '- **表面法线** (−1, 0, 0)，朝船尾；来弹从正后方 (1.000, −0.002, 0.001) 射入喷口。',
      '- **贴花** 盒式贴花沿 UE +X 投射（射入风扇面）：96 × 96 cm（Y × Z），深 44 cm（风扇面后 40 cm 到面内 4 cm）；盒心 %s，UE DecalSize 半尺寸 (22, 48, 48)。贴图 1024²（10.7 px/cm）：破口半径 %s–%s cm（名义 16，同 ART-COMBAT-06），翻边、烟熏到 %s–%s cm，46 cm 外全透明。' % (
          vec(BOXC), f1(TX['holeRadiusCm']['min']), f1(TX['holeRadiusCm']['max']), f1(TX['sootRadiusCm']['min']), f1(TX['sootRadiusCm']['max'])),
      '- **落点** 实船 %d 个三角形：风扇面 %d，喇叭内壁与整流锥斜面 %d；烟熏在喇叭上壁按投射拉长约 1.3 倍，追尾高位机位能看到。' % (Tg['triangles'], Tg['facingAftTriangles'], Tg['slantedTriangles']),
      '- **与喷口净距**：贴花中心离排气轴 %s；破口内缘离轴 %s；破口外缘超出风扇外缘（r 54）%s，落到喇叭壁根部。尾焰锥根半径 %s（限功）/ %s（满推），贴花中心在锥外 %s / %s，破口靠轴的约 1/3 被尾焰叠亮。喷口出口在风扇面后 %s，贴花盒后端离出口 %s，不会投到外壳外表面；整流锥尖在风扇面后 %s。' % (
          f1(C['hitToExhaustAxisCm']), f1(C['holeInnerEdgeToAxisCm']), f1(C['holePastFanRimCm']), f1(C['plumeRootRadiusCm']['limited']), f1(C['plumeRootRadiusCm']['full']),
          f1(C['decalCentreOutsidePlumeRootCm']['limited']), f1(C['decalCentreOutsidePlumeRootCm']['full']), f2(C['nozzleExitAftOfFanCm']), f2(C['decalBoxAftFaceToExitCm']), f1(C['hubTipAftOfFanCm'])),
      '- **画面大小**：破口直径 720p 约 %d px，1080p 约 %d px（追尾、侧后相同）。' % (round(D['screens']['chase']['holePx']), round(D['screens']['chase']['holePx'] * 1.5)),
      '- 剖面与数字见 `dd-03-贴花与净距.png`；全部字段在 `data/drive-breach-decal.json`。', '',
      '## 能随战损切换的资源', '',
      '- `textures/T_K01_DriveBreach_BC.png`（sRGB，A = 不透明度）、`T_K01_DriveBreach_N.png`（DirectX）、`T_K01_DriveBreach_ORM.png`（AO / 粗糙 / 金属）。建议做成 DBuffer 盒式贴花，挂在 `thrust_l_breach`，按「破口」状态开关。',
      '- 风扇发光遮罩：中心 y −471.81 / z 125.94（风扇面 x −1197.2），破口半径 16、烟熏 40 cm，发光 × (1 − 贴花不透明度)。DBuffer 贴花压不暗自发光，限功时的黑缺口要靠这个遮罩。',
      '- 贴花 UV 约定 u = UE +Y、v = UE +Z；引擎里贴花 UV 朝向请实测，必要时在材质里翻转。', '',
      '## 字段缺口（工程）', '']
md += ['%d. %s' % (i + 1, t) for i, t in enumerate([
    '每侧推进需要一个持久的「破口」状态：受击置位，隔离、旁路限功保持，船坞彻修清除。现有 `FTwinDrive` 只有 `Port` / `Starboard` 出力和 `ImpactAge`；`FFieldPatch` 注明是可重置的演练档，不是战役损伤。',
    '破口位置要落在网格上：命中瞬间的网格落点与法线，或固定挂点 `thrust_l_breach`。`FIncoming::ContactLocal` 是椭球接触点（约 −1230.0, −471.7, 125.9），在风扇面后 32.8 cm 的空中，不能直接放贴花。',
    '风扇发光材质需要每侧出力（ART-FLIGHT-03 已提）和上面的破口遮罩。',
    '彻修完成事件：关闭贴花与遮罩。'])]
md += ['', '价格、修理规则和碰撞由工程维护；喷气、火花等特效精修排在后面。', '',
       '## 关于 ART-FLIGHT-03 的破口', '',
       '复核时发现 ART-FLIGHT-03 `fp_render.py` 里破口圆片的不透明度色带两端都是黑色，整片透明，所以那批隔离 / 限功图里其实看不到破口（ART-COMBAT-06 的检视机位图不受影响）。ART-FLIGHT-03 保持冻结；破口外观以本包为准。', '',
       '## 文件', '',
       '- `renders/`：1080p 四态 × 追尾 / 侧后（8 张），720p 隔离、旁路限功 × 两机位（4 张）；720p 受击前 / 回港彻修引用 ART-FLIGHT-03 原图（SHA 见 `data/inputs.json`）。',
       '- `data/damage.json`（状态、机位、屏幕坐标、贴花落点、净距）、`data/probe.json`（喷口实测：风扇面、整流锥、喇叭壁半径、出口）、`data/decal-texture.json`、`data/drive-breach-decal.json`（给工程的字段）。',
       '- `source/`：`dd_probe.py`、`dd_textures.py`、`dd_render.py`（由 ART-FLIGHT-03 `fp_render.py` 复制后修改）、`dd_sheets.py`、`dd_package.py`。', '',
       '## 仍需工程确认', '',
       '- 命中点、风扇面与喷口尺寸量自冻结 C01 里的红隼导入网格；请按实船核对风扇面位置与喇叭壁。',
       '- 本样板用分离的发光圆片代替风扇发光材质；实装时破口黑缺口取决于发光遮罩。']
open(os.path.join(W, 'dd-damage.md'), 'w', encoding='utf-8', newline='\n').write('\n'.join(md))
# MAIN331: between the shipyard's inspection and the end of the full repair, what is still missing (only real gaps)
gap = ['# 带伤回港：船坞检测到彻修结束的缺项（MAIN331）', '',
       '按 ART-UI-10 的启明港「船坞」流程逐步对照现有资源（检测结果两行 → 彻修报价 → 确认 → 写盘 → 左推进机组正常、装甲完好）。只列真正缺的；已有的写明出处，不再新做。', '',
       '| 步骤 | 需要的物件 | 现状 |', '|---|---|---|',
       '| 带伤停在启明 7 号泊位 | 船外看得到的破口 | 有：本包贴花（候选）。缺：每侧持久「破口」状态与落点，见下 1、2 |',
       '| 船坞检测 | 「左推进机组 限功 69 % / 受损 39 %」「左推进舱装甲 破口」两行 | 机组出力已有（`FTwinDrive`）；装甲破口没有运行时来源，同下 1。检测画面用 ART-UI-10 样板，不需要扫描设备等新模型 |',
       '| 彻修报价 · 自备件 | 柜里的抢修包，确认后 1 → 0 / 2 | 有：ART-GP-011 抢修包与双格柜（候选），空格地垫显示用掉 |',
       '| 彻修报价 · 港供件 | 港口提供的件 | 不需要实物：确认后直接装好。价格、工时留给工程（已知未定） |',
       '| 确认与写盘 | 一次提交费用、用料和船况 | 工程事务；按《舰载武器与防护》一次提交，没有「修理中」中间态，所以不需要脚手架、吊装或遮盖物 |',
       '| 彻修结束 | 外壳复原、推进 100 %、柜格少一件 | 有：本包贴花与发光遮罩关闭即复原（与受击前逐像素相同）；尾焰沿用 ART-FLIGHT-03；柜格沿用 ART-GP-011 |', '',
       '## 真正缺的', '',
       '1. **每侧持久「破口」状态**（工程字段）：受击置位，隔离、旁路限功、出港、读档都保持，只有船坞彻修清除。现有 `FTwinDrive` 只有出力与 `ImpactAge`，`FFieldPatch` 是可重置演练档。',
       '2. **破口落点**（工程字段）：命中瞬间的网格落点与法线，或固定挂点 `thrust_l_breach`；`FIncoming::ContactLocal` 在风扇面后 32.8 cm 的空中，不能直接用。',
       '3. **风扇发光材质的破口遮罩**（工程材质参数）：DBuffer 贴花压不暗自发光，旁路限功时左风扇的黑缺口只能靠遮罩；参数见 `data/drive-breach-decal.json` → `glowMask`。',
       '4. **工作台「船坞」页没有装进游戏**：ART-UI-10 仍是交互样板（ArtRequests MAIN326 记录）。港供件与工时价格未定，同属工程。', '',
       '不缺：新模型、检测设备、维修脚手架或吊装道具、港供件实物、第二套破口贴图（本贴图与落点无关，可按任意落点和法线摆放）。若以后给彻修加入「修理中」的工时等待，再补停坞维修外观。']
open(os.path.join(W, 'dd-gaps-带伤回港.md'), 'w', encoding='utf-8', newline='\n').write('\n'.join(gap))
readme = '\n'.join(['# ART-COMBAT-07 · 红隼推进舱外伤（staging-p0 候选）', '',
    '左推真实命中点（ART-COMBAT-06）上的破口贴花，在 ART-FLIGHT-03 的追尾、侧后机位按受击前、隔离、旁路限功、回港彻修四态对照：临修后尾焰恢复但破口还在，彻修后外壳复原。没有改 Unreal、玩法、碰撞或存档。', '',
    '- 命中点 UE %s cm，法线 (−1, 0, 0)；贴花 96 × 96 cm、深 44 cm，沿 +X 投射；贴花中心离排气轴 48.0 cm，盒后端离喷口出口 %s cm。' % (vec(HIT), f2(C['decalBoxAftFaceToExitCm'])),
    '- 720p 受击前 / 回港彻修与 ART-FLIGHT-03 加推原图逐像素相同，引用原图。',
    '- MAIN331：带伤回港从船坞检测到彻修结束的真正缺项见 `dd-gaps-带伤回港.md`（四项，都是工程字段或界面接入，不需要新模型）。', '', '详见 `dd-damage.md`。'])
open(os.path.join(W, 'README-package.md'), 'w', encoding='utf-8', newline='\n').write(readme)
files = {'README.md': os.path.join(W, 'README-package.md'), 'dd-damage.md': os.path.join(W, 'dd-damage.md'), 'dd-gaps-带伤回港.md': os.path.join(W, 'dd-gaps-带伤回港.md')}
for n in ('damage.json', 'probe.json', 'decal-texture.json', 'drive-breach-decal.json'): files['data/' + n] = os.path.join(W, 'data', n)
for n in H['textures']: files['textures/' + n] = os.path.join(W, 'textures', n)
for n in ('dd-01-追尾.png', 'dd-02-侧后.png', 'dd-03-贴花与净距.png'): files[n] = os.path.join(W, n)
for r in D['renders']:
    if r['size'][1] == 720 and not r['damaged']: continue                    # referenced: ART-FLIGHT-03 boost frames
    files['renders/' + r['file']] = os.path.join(W, 'renders', r['file'])
for n in sorted(os.listdir(SRC)):
    if os.path.isfile(os.path.join(SRC, n)): files['source/' + n] = os.path.join(SRC, n)
json.dump({'inputs': FP, 'pixelChecks': SAME, 'referenced720': REF, 'generator': 'dd_package.py'}, open(os.path.join(W, 'data', 'inputs.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
files['data/inputs.json'] = os.path.join(W, 'data', 'inputs.json')
assert not os.path.exists(PKG), 'staging-p0 exists'
tmp = PKG + '.partial'; shutil.rmtree(tmp, ignore_errors=True); os.makedirs(tmp)
for rel, src in files.items():
    dst = os.path.join(tmp, *rel.split('/')); os.makedirs(os.path.dirname(dst), exist_ok=True); shutil.copyfile(src, dst)
open(os.path.join(tmp, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (sha(os.path.join(tmp, *r.split('/'))), r) for r in sorted(files)))
for i in range(6):
    try: os.rename(tmp, PKG); break
    except OSError: time.sleep(3)
for line in open(os.path.join(PKG, 'SHA256SUMS.txt'), encoding='utf-8').read().splitlines():
    hh, rel = line.split('  ', 1); assert sha(os.path.join(PKG, *rel.split('/'))) == hh, rel
size = sum(os.path.getsize(os.path.join(dp, f)) for dp, _, fs in os.walk(PKG) for f in fs)
print('PACKAGE', PKG, 'files', len(files) + 1, '%.1f MB' % (size / 1e6), 'SHA256SUMS', sha(os.path.join(PKG, 'SHA256SUMS.txt')), json.dumps(SAME))
