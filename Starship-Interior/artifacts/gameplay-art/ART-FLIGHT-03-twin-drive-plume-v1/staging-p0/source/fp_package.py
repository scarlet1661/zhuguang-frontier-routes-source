# ART-FLIGHT-03 (Claude): freezes the twin drive plume comparison into staging-p0 - 12 renders (6 states x chase / rear-side, one fixed
# exposure per camera), two boards, the measured brightness chart, two short loops, plume.json, fp-check.json, fp-plume.md with the nozzle
# sockets and exhaust axes engineering must confirm, README, source and SHA256SUMS - then verifies. GP008 and the C01 scene stay frozen.
# Usage: python fp_package.py <游戏 root> <package dir>
import sys, os, json, shutil, hashlib, time
ROOT, K = sys.argv[1:3]; W = os.path.join(K, 'work'); SRC = os.path.join(K, 'source'); PKG = os.path.join(K, 'staging-p0')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
rp = lambda rel: os.path.join(ROOT, *rel.split('/'))
GA = 'Starship-Interior/artifacts/gameplay-art/'
INPUTS = [GA + 'ART-GP-008-combat-feedback-v1/staging-p1/effects.json', GA + 'ART-GP-008-combat-feedback-v1/staging-p1/textures/standard/T_GP008_thrust.png',
          GA + 'ART-GP-008-combat-feedback-v1/staging-p1/SHA256SUMS.txt', GA + 'ART-COMBAT-01-visual-integration-v1/staging-p1/blend/C01_encounter_preview.blend',
          GA + 'ART-COMBAT-06-drive-repair-v1/staging-p0/SHA256SUMS.txt', 'Starship-Unreal-Lab/Docs/ArtRequests.md', 'Starship-Unreal-Lab/Plugins/WayfarerRuntime/Source/WayfarerRuntime/Public/WayfarerPursuit.h']
FP = {rel: sha(rp(rel)) for rel in INPUTS}
D = json.load(open(os.path.join(W, 'data', 'plume.json'), encoding='utf-8')); CHK = json.load(open(os.path.join(W, 'fp-check.json'), encoding='utf-8'))
assert CHK['passed'], [k for k, v in CHK['run'].items() if not v]
N = D['nozzles']; S = D['scale']; I = D['intensity100']
md = ['# 红隼双推进尾焰 · 对照与接线说明（staging-p0）', '',
      '依据 MAIN327 与 ArtRequests 待办「红隼 K-01 主推进器喷流」。直接用冻结 GP008 的 `thrust` 序列帧与可选锥面（未改贴图），放在冻结 C01 场景的红隼船体上；Blender 只读打开，未保存。', '',
      '## 六个状态（每侧出力 o = 该侧实际推力）', '',
      '| 状态 | 左推 | 右推 | 依据 |', '|---|---|---|---|',
      '| 加推 | 100% | 100% | 双机满推 |', '| 滑行 | 0（运转，怠速微光） | 0（运转，怠速微光） | 收油，推力随之淡出 |',
      '| 左推隔离 · 不配平 | 隔离（熄灭） | 100% | `Port = 0`，右推照常 |', '| 左推隔离 · 配平 | 隔离（熄灭） | 0（被配平压到 0，怠速微光） | 配平取 `Available() = min`，完好的右推也降到零 |',
      '| 旁路限功 · 配平 | 69% | 69% | `Port = Lerp(0.3884, 1, .5)`，配平后两侧相同 |', '| 旁路限功 · 不配平 | 69% | 100% | 左推恢复一部分，右推满推 |', '',
      '隔离以后左喷口风扇面一直有破口（ART-COMBAT-06 的实际命中点）。', '',
      '## 出力 → 表现（候选映射）', '',
      '- GP008 `thrust` 按喷口直径放大 %.2f 倍（风扇直径约 108 cm / GP008 设计喷口 62 cm）：满推长 %.0f cm、宽 %.0f cm。' % (S, 300 * S, 110 * S),
      '- 每侧：`Intensity = %.1f × o`，长度 × (0.45 + 0.55 o)，宽度 × (0.8 + 0.2 o)；o = 0 时 `Enabled = false`。`Tint` = (%.2f, %.2f, %.2f)，加法混合（RGB × A × Tint × Intensity）。' % (I, *D['tint']),
      '- 侧面看用绕排气轴转向镜头的贴片；正后方用 GP008 锥面（UV 移到同一序列格）。',
      '- 喷口风扇发光：运转 0.15 + 0.85 o（滑行留怠速微光），隔离 0（全黑）——据此把「滑行」和「停推」分开。',
      '- 亮度 %.1f 是本对照的固定曝光（AgX，曝光 0）下满推不过曝的值；运行时请按实机曝光再标定，比例关系不变。' % I, '',
      '## 需工程确认的喷口挂点与排气方向（候选，量自冻结 C01 场景的红隼导入网格）', '',
      '| 挂点 | 位置（UE 船体坐标 cm） | 排气方向 | 尺寸 |', '|---|---|---|---|',
      '| `thrust_l`（左推） | (%.1f, %.1f, %.1f) | (−1, 0, 0) | 风扇面半径 54 cm；喷口外唇 x ≈ −1243、半径约 110 cm |' % tuple(N['port']),
      '| `thrust_r`（右推） | (%.1f, %.1f, %.1f) | (−1, 0, 0) | 同上 |' % tuple(N['stbd']),
      '| `thrust_l_breach`（破口贴花） | (−1198.1, −471.8, 125.9) | 法线 (−1, 0, 0) | 孔 16 cm、焦痕 34 cm（ART-COMBAT-06 候选） |', '',
      '- 位置取风扇面中心（凹进喷口外唇约 46 cm），尾焰轴心 (0.09, 0.5) 放在这里，序列 +X 朝排气方向（GP008 约定：`thrust_*.forward` = 排气方向，推力取反）。',
      '- 请核对：实船地图里的红隼网格与冻结导入是否同一套坐标；两喷口是否有外撇或下倾（本稿按纯 −X）；喷口发光材质能否按每侧出力调亮度（现装两侧恒亮）。', '',
      '## 核对', '',
      '`fp-check.json`：%d 项全过。在每张渲染上取喷口后方 2 m 处的平均亮度，减去滑行帧、再除以同侧加推帧：出力为 0 的一侧读数为 0；两侧出力相同时读数相差不超过 12%%；出力较高的一侧更亮；限功 69%% 落在熄灭与满推之间（见 `fp-03-亮度.png`）。' % CHK['checks'], '',
      '## 文件', '',
      '- `fp-01-追尾.png`、`fp-02-侧后.png`：同机位、同曝光的六状态对照。`fp-03-亮度.png`：实测亮度 vs 实际出力。',
      '- `clips/fp-chase.gif`、`clips/fp-rearside.gif`：两组短样（六状态依次，每状态 1.2 秒）。',
      '- `renders/`：12 张原始渲染（1280×720，Cycles CPU）。`data/plume.json`：挂点、参数、屏幕投影与每张图画了什么。']
open(os.path.join(W, 'fp-plume.md'), 'w', encoding='utf-8', newline='\n').write('\n'.join(md))
readme = '\n'.join(['# ART-FLIGHT-03 · 红隼双推进尾焰对照（staging-p0）', '',
    '冻结 GP008 尾焰放到红隼两个喷口上，追尾与侧后两组固定机位、固定曝光，对照加推、滑行、左推隔离（不配平 / 配平）、旁路限功（配平 / 不配平）。每侧亮度与长度只跟该侧实际出力。没有改 GP008、C01 场景或 Unreal 工程。', '',
    '详见 `fp-plume.md`；需工程确认的挂点在其中单列。'])
open(os.path.join(W, 'README-package.md'), 'w', encoding='utf-8', newline='\n').write(readme)
files = {'README.md': os.path.join(W, 'README-package.md'), 'fp-plume.md': os.path.join(W, 'fp-plume.md'), 'fp-check.json': os.path.join(W, 'fp-check.json'),
         'data/plume.json': os.path.join(W, 'data', 'plume.json'), 'clips/fp-chase.gif': os.path.join(W, 'clips', 'fp-chase.gif'), 'clips/fp-rearside.gif': os.path.join(W, 'clips', 'fp-rearside.gif')}
for n in ('fp-01-追尾.png', 'fp-02-侧后.png', 'fp-03-亮度.png'): files[n] = os.path.join(W, n)
for r in D['renders']: files['renders/' + r['file']] = os.path.join(W, 'renders', r['file'])
for n in sorted(os.listdir(SRC)):
    if os.path.isfile(os.path.join(SRC, n)): files['source/' + n] = os.path.join(SRC, n)
json.dump({'inputs': FP, 'generator': 'fp_package.py'}, open(os.path.join(W, 'data', 'inputs.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1); files['data/inputs.json'] = os.path.join(W, 'data', 'inputs.json')
assert not os.path.exists(PKG), 'staging-p0 exists'
tmp = PKG + '.partial'; shutil.rmtree(tmp, ignore_errors=True); os.makedirs(tmp)
for rel, src in files.items():
    dst = os.path.join(tmp, *rel.split('/')); os.makedirs(os.path.dirname(dst), exist_ok=True); shutil.copyfile(src, dst)
open(os.path.join(tmp, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (sha(os.path.join(tmp, *r.split('/'))), r) for r in sorted(files)))
for i in range(6):
    try: os.rename(tmp, PKG); break
    except OSError: time.sleep(3)
for line in open(os.path.join(PKG, 'SHA256SUMS.txt'), encoding='utf-8').read().splitlines():
    h, rel = line.split('  ', 1); assert sha(os.path.join(PKG, *rel.split('/'))) == h, rel
size = sum(os.path.getsize(os.path.join(dp, f)) for dp, _, fs in os.walk(PKG) for f in fs)
print('PACKAGE', PKG, 'files', len(files) + 1, '%.1f MB' % (size / 1e6), 'checks', CHK['checks'], 'SHA256SUMS', sha(os.path.join(PKG, 'SHA256SUMS.txt')))
