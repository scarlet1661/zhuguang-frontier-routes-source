# ART-WORLD-03 P1 material sample (Claude): assemble staging-p1-material-sample from the work dir, write manifest / README /
# SHA256SUMS, then run the read-only checker on it and on three defective copies (all reports outside, real paths).
# Usage: python package_w03p1mat.py <source dir> <游戏 root> <work dir> <staging dir> <report dir outside>
import sys, os, json, shutil, hashlib, subprocess
import numpy as np
from PIL import Image
SRC, ROOT, WORK, PKG, REP = (os.path.realpath(a) for a in sys.argv[1:6])
if os.path.exists(PKG) and os.listdir(PKG):
    raise SystemExit('package exists and is frozen: %s' % PKG)
if os.path.normcase(os.path.commonpath([PKG, REP])) == os.path.normcase(PKG):
    raise SystemExit('reports must stay outside the package')
os.makedirs(REP, exist_ok=True); sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
PAR = json.load(open(os.path.join(SRC, 'material_params.json'), encoding='utf-8')); S = os.path.join(WORK, 'sample')
TS = json.load(open(os.path.join(S, 'data', 'tex_stats.json'), encoding='utf-8'))
P0REL = 'Starship-Interior/artifacts/gameplay-art/ART-WORLD-03-mining-surroundings-v1/staging-p0'; P0SUM = 'd9e6c04315d528c1dfa86cad5fa43518930d13b3561b859e298cd7dcd8d08de0'
if sha(os.path.join(ROOT, P0REL, 'SHA256SUMS')) != P0SUM or sha(os.path.join(ROOT, PAR['contract'][0])) != PAR['contract'][1]:
    raise SystemExit('frozen P0 or the MAIN271 contract changed')
for d in ('textures', 'params', 'source/heights', 'previews'):
    os.makedirs(os.path.join(PKG, d), exist_ok=True)
for fn in sorted(os.listdir(os.path.join(S, 'textures'))):
    shutil.copy2(os.path.join(S, 'textures', fn), os.path.join(PKG, 'textures', fn))
for fn in sorted(os.listdir(os.path.join(S, 'heights'))):
    shutil.copy2(os.path.join(S, 'heights', fn), os.path.join(PKG, 'source', 'heights', fn))
shutil.copy2(os.path.join(S, 'data', 'tex_stats.json'), os.path.join(PKG, 'source', 'heights', 'tex_stats.json'))
shutil.copy2(os.path.join(SRC, 'material_params.json'), os.path.join(PKG, 'params', 'material_params.json'))
for fn in sorted(os.listdir(SRC)):
    if fn.endswith(('.py', '.json')):
        shutil.copy2(os.path.join(SRC, fn), os.path.join(PKG, 'source', fn))
shutil.copy2(os.path.join(S, 'source', 'W03P1_material_sample.blend'), os.path.join(PKG, 'source', 'W03P1_material_sample.blend'))
boards = [('W03P1MAT-1-neutral.png', '中性光材质对照（CPU，非实机）'), ('W03P1MAT-2-p0-camera.png', '固定 P0 机位对照，MAIN257 19° 太阳（CPU，非实机）')]
for fn, _ in boards:
    shutil.copy2(os.path.join(WORK, 'boards', fn), os.path.join(PKG, 'previews', fn))
CH = {'BC': ('sRGB', 'RGB albedo; no light, no AO'), 'N': ('linear', 'tangent-space normal, DirectX (G = -dH/dv, v along image rows downward)'),
      'ORM': ('linear', 'R ambient occlusion (cavities), G roughness, B metallic = 0')}
tex = []
for s in ('Regolith', 'Rock'):
    for c in ('BC', 'N', 'ORM'):
        fn = 'T_W03_%s_%s.png' % (s, c); p = os.path.join(PKG, 'textures', fn); im = Image.open(p)
        tex.append({'file': 'textures/' + fn, 'sha256': sha(p), 'set': s, 'channel': c, 'sizePx': list(im.size), 'mode': im.mode, 'colourSpace': CH[c][0], 'meaning': CH[c][1],
                    'tileM': PAR['texture']['tileM'], 'compression': PAR['texture']['compression'][c]})
manifest = {'asset': 'ART-WORLD-03 P1 material sample (Regolith, Rock)', 'task': 'MAIN271 - MAIN273', 'author': 'Claude', 'date': '2026-10-31',
            'status': 'material sample for engineering intake; terrain geometry, pit, sun, LOD meshes and loading unchanged',
            'flags': {'prototypeOnly': True, 'unrealVerified': False, 'gpuVerified': False, 'installed': False},
            'contract': {'path': PAR['contract'][0], 'sha256': PAR['contract'][1]}, 'frozenP0': {'path': P0REL, 'SHA256SUMS': P0SUM, 'use': 'read only (fixed cameras and geometry for board 2)'},
            'textures': tex, 'textureStats': TS, 'materials': PAR['materials'], 'vertexColourMasks': PAR['vertexColourMasks'],
            'boards': [{'file': 'previews/' + fn, 'label': lab} for fn, lab in boards],
            'editableSource': {'generator': 'source/w03p1_tex.py', 'params': 'params/material_params.json (= source/material_params.json)', 'heights16bit': 'source/heights/',
                               'blend': 'source/W03P1_material_sample.blend (texture paths relative)', 'blenderStage': 'source/w03p1_matsample.py', 'boards': 'source/w03p1_boards.py'},
            'checker': 'python source/w03p1_matcheck.py <this package> <游戏 root> <report outside the package>'}
json.dump(manifest, open(os.path.join(PKG, 'manifest.json'), 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
mR, mK, mD, mH = (PAR['materials'][k] for k in ('MI_W01_MoonRegolith', 'MI_W01_MinePitRock', 'MI_W03_DumpRock', 'MI_W03_HaulRoad'))
st = TS['sets']; ns = mR['normalStrength']
README = f"""# ART-WORLD-03 石脊矿港 · P1 材质样板（月壤 + 坑壁岩面）

作者 Claude · 2026-10-31 · 任务 MAIN271–273 · 接口契约 `{PAR['contract'][0]}`（SHA `{PAR['contract'][1]}`）。
完整哈希见 `SHA256SUMS`，逐文件信息见 `manifest.json`。

## 0 边界（先读）

- **只是材质样板。** `prototypeOnly: true`；`unrealVerified`、`gpuVerified`、`installed` 都是 false。CPU 拼板不是实机验收。
- **两套共享贴图，共 6 张，不设第三套。**
  - 废石场复用岩面贴图，只换材质实例的色调和铺展尺度；
  - 运矿路和台阶路面用月壤贴图的压实变体 `MI_W03_HaulRoad`，现装平色 `VHaulRoad` 作备选；
  - 碎石、尾矿池沿用现装材质。
- **不烘焙光照，不提亮。** BaseColor 里没有光照和 AO；AO 只在 ORM 的 R 通道。也没有用高频颗粒或整体提亮去掩盖 19° 背光。
- **不改其他东西：** 地形几何、坑位、太阳方向、LOD 网格、旧地形替换、加载距离、碰撞（仍为 NoCollision）都没改；冻结 P0 只读；港坪、航路、门梯、装卸、玩法、存档、Unity 备用都没动，也没写 Unreal。
- **工程方向按契约：** 传统 LOD0/1/2、不用 Nanite；导入时保留作者提供的角点法线和切线；顶点色 R 岩面 / G 扬尘 / B 矿粉 / A = 1，三个通道各自独立。

## 1 贴图（`textures/`）

| 文件 | 通道 | 色彩空间 | 含义 | 尺寸 | 物理尺寸 |
|---|---|---|---|---|---|
""" + '\n'.join('| `%s` | %s | %s | %s | %d px | %.0f m |' % (t['file'].split('/')[-1], t['channel'], t['colourSpace'], t['meaning'], t['sizePx'][0], t['tileM']) for t in tex) + f"""

- **尺度：** 每张 2048 px 对应 4 m（约 {TS['mmPerPx']} mm/px）。
- **无缝平铺：** 周期噪声、周期 Worley、跨边界的卵石和小坑，接缝不比图内更明显（检查器逐图核对）。
- **月壤：**
  - BaseColor 线性均值 {st['Regolith']['baseColorMeanLinear']}，等于现装 VGround，新地面能接上现装场地；
  - 内容：0.4–1.6 m 的缓起伏、1–8 cm 半埋卵石、6–40 cm 小坑；细颗粒能量压低；
  - 不设 4 m 整块尺度的起伏：CPU 落坪视角在 50–150 m 处出现过 4 m 网格，已去掉；更大的变化交给 64 m 宏变化和地形本身；
  - 粗糙度 {st['Regolith']['roughnessRange'][0]:.2f}–{st['Regolith']['roughnessRange'][1]:.2f}。
- **岩面：**
  - BaseColor 线性均值 {st['Rock']['baseColorMeanLinear']}，比月壤暗；
  - 内容：
    - 顺层理拉长的爆破块体（约 1.3 × 0.7 m），每块有自己的断面倾角；
    - 节理沿长度时开时合（约一半闭合），深浅不一；
    - 15–45 cm 的水平层理台坎与冷暖色带（贴图行向 = 侧面投影的世界向下）；
    - 不用细碎块网格：更小、更规整的块体在 7 m 处会像砌石墙；
  - 粗糙度 {st['Rock']['roughnessRange'][0]:.2f}–{st['Rock']['roughnessRange'][1]:.2f}。
- **法线：** 由 16 位高度源（`source/heights/`）按 DirectX 约定求出，G = −∂H/∂v，v 沿图像行向下。导入时不翻绿。

## 2 材质参数与铺展尺度（`params/material_params.json`）

| 材质 | 贴图 | UV | 近处铺展 | 远处处理 | 色调 / 粗糙度 |
|---|---|---|---|---|---|
| `MI_W01_MoonRegolith` | 月壤 | 世界 XY | {mR['tileNearM']:.0f} m | {mR['farBlendStartM']:.0f} m 起用 {mR['farBlendLengthM']:.0f} m 渐变到 {mR['tileFarM']:.0f} m 一块；宏变化：同一 BaseColor 按 {mR['macroVariation']['tileM']:.0f} m 一块取亮度，颜色 × lerp(1, 亮度 / {mR['macroVariation']['meanLum']}, {mR['macroVariation']['strength']})；法线强度 {ns['near']} → {ns['far']}（{ns['fadeStartM']:.0f}–{ns['fadeEndM']:.0f} m） | 近处 ×1；{mR['tintBlendStartM']:.0f}–{mR['tintBlendEndM']:.0f} m 过渡到 ×{mR['tintFar']}（= 矿月轨道均值） |
| `MI_W01_MinePitRock` | 岩面 | 三平面（或 P0 盒投影 UV0） | {mK['tileNearM']:.0f} m | 法线强度 {mK['normalStrength']['near']} → {mK['normalStrength']['far']}（{mK['normalStrength']['fadeStartM']:.0f}–{mK['normalStrength']['fadeEndM']:.0f} m） | ×1；用于坑壁、> 28° 陡坡、石脊南坡 |
| `MI_W03_DumpRock` | 岩面（共用） | 三平面 | {mD['tileNearM']:.0f} m | 同岩面 | ×{mD['tint']}，粗糙度 +{mD['roughnessOffset']}（翻倒的废石，偏浅偏暖、块更粗） |
| `MI_W03_HaulRoad` | 月壤（共用） | 世界 XY | {mH['tileNearM']:.0f} m | 法线强度 {mH['normalStrength']['near']} → {mH['normalStrength']['far']}（{mH['normalStrength']['fadeStartM']:.0f}–{mH['normalStrength']['fadeEndM']:.0f} m） | ×{mH['tint']}（= 现装 VHaulRoad 色，比松散月壤暗约 23%），粗糙度 {mH['roughnessOffset']}；压实路面，法线弱、表面平整；路边扬尘走 G 遮罩 |
| `MI_AGP005B_VHaulRoad`（备选）/ `VGravel` / `VPond` | 现装平色 | — | — | — | 不改 |

**远距与 mip：**
- **mip：** 标准盒式 mip，不锐化，不用 mip 偏置；法线图 BC5，mip 由引擎按规范化法线生成；粗糙度随 mip 自然平均，不另调。
- **月壤：** 近处 4 m 一块，{mR['farBlendStartM']:.0f}–{mR['farBlendStartM'] + mR['farBlendLengthM']:.0f} m 渐变到 {mR['tileFarM']:.0f} m 一块，避免远处重复和摩尔纹；{mR['macroVariation']['tileM']:.0f} m 宏变化打散重复；法线强度在 {ns['fadeStartM']:.0f}–{ns['fadeEndM']:.0f} m 从 {ns['near']} 降到 {ns['far']}，避免低太阳角下远处闪烁；{mR['tintBlendStartM']:.0f}–{mR['tintBlendEndM']:.0f} m 色调过渡到轨道均值。
- **岩面：** 4 m 三平面；法线强度 {mK['normalStrength']['fadeStartM']:.0f}–{mK['normalStrength']['fadeEndM']:.0f} m 降到 {mK['normalStrength']['far']}。
- 距离按相机距离计。如果 Codex 用 LOD 档位代替相机距离，阈值可以对到 LOD 切换距离上。

## 3 顶点色遮罩（契约 Q3：R 岩面 / G 扬尘 / B 矿粉 / A = 1，三通道独立）

- 处理顺序：先按 R 混岩面，再叠 B 矿粉，最后叠 G 扬尘。
- **R：** layer = lerp(月壤层, 岩面层（三平面）, R)。
- **B 矿粉：** BaseColor = lerp(c, {PAR['vertexColourMasks']['B_mineralPowder']['colourLinear']}, 0.7 B)，粗糙度 → 0.96。颜色取 AGP005B 的矿尘色。
- **G 扬尘：** BaseColor = lerp(c, {PAR['vertexColourMasks']['G_dust']['colourLinear']}, 0.75 G)，粗糙度 → 0.97，法线强度 × (1 − 0.6 G)。
- 拼板 1 前排三条就是 R / G / B 各自 0→1 的效果。材质适配由 Codex 实现；现装材质不声称支持这些输入。

## 4 CPU 拼板（`previews/`，最多两张，都不是实机）

1. **`W03P1MAT-1-neutral.png`：** 中性光 1:1 示意剖面，全景加人眼高近看各一张。内容有月壤、70° 切岩坑壁与台阶路面、37° 废石场坡面与碎石顶面、运矿路、尾矿池、R / G / B 遮罩条，以及 2 m 色环杆作尺度。另附 6 张贴图缩略图。
2. **`W03P1MAT-2-p0-camera.png`：** 冻结 P0 的两个固定机位（进近、落坪第一人称），MAIN257 19° 太阳。左为 P0 平色预览，右为材质样板。坑位、太阳、曝光都没改。

## 5 检查器（只读，失败即停，报告写包外，路径按真实路径解析）

```
python source/w03p1_matcheck.py <本包> <游戏根目录> <包外报告.json>
```

检查项：
- 哈希；标志；契约与冻结 P0 钉住；6 张图齐全；PNG / RGB / 2048；
- ORM：B = 0、AO ≥ 0.5、粗糙度 0.75–1；BaseColor 均值等于目标、无截断、反差适度；
- 法线向量；DirectX 约定（由源高度复算，OpenGL 号必须明显更差）；
- 平铺接缝；细颗粒能量 ≤ 10%；BaseColor 与任意方向 N·L 的相关 ≤ 0.3（无烘焙光照）；
- 参数完整、数值有限、遮罩符合契约；拼板 ≤ 2 且标注 CPU / 非实机；只用相对路径（.blend 里贴图路径为 `//../textures/`）。

## 6 待 Codex（实机验收项）

- 导入：色彩空间（BC sRGB，N / ORM 线性）、法线不翻绿、压缩格式（BC1 / BC5）。
- 材质适配：顶点色遮罩的实现，远近铺展与法线渐弱。
- 运矿路：是否用 `MI_W03_HaulRoad` 替换现装平色 `VHaulRoad`。替换后与现装港坪道路接口处的色差要看实机。
- 实机观感：19° 背光下进近和落坪时能否分清土壤、切岩、道路；近处尺度是否合适；16 m 远铺展加 64 m 宏变化后还能不能看出重复。
- 实际显存（估算约 21.3 MiB）。

## 7 后续精修建议（非阻断，等实机回执后再做）

- **岩面块体：** 细碎块网格已经去掉，但大块的边界仍是直线。可以给块体边缘加倒角，并用碎屑填缝。
- **废石场：** 和坑壁共用岩面，水平层理纹出现在翻倒的废石坡上不太对。可以在 `MI_W03_DumpRock` 里旋转 UV 或做三平面混合来减弱层理，不用加贴图。
- **运矿路：** 车辙和压痕需要沿路向的 UV，等正式几何定了再加。
- **月壤：** 如果实机远处仍显平，先调宏变化强度（参数），不加颗粒。

## 8 文件

- `textures/`：6 张贴图。
- `params/material_params.json`：材质参数（与 `source/` 中的同名文件相同）。
- `source/`：生成器、Blender 样板与渲染脚本、拼板、检查器、打包脚本、16 位高度源、可编辑 `.blend`。
- `previews/`：2 张拼板。
- `manifest.json`、`SHA256SUMS`。
"""
open(os.path.join(PKG, 'README.md'), 'w', encoding='utf-8', newline='\n').write(README)


def sums(pkg):
    rows = []
    for dp, _, fs in os.walk(pkg):
        for fn in fs:
            rel = os.path.relpath(os.path.join(dp, fn), pkg).replace(os.sep, '/')
            if rel != 'SHA256SUMS':
                rows.append('%s  %s' % (sha(os.path.join(dp, fn)), rel))
    open(os.path.join(pkg, 'SHA256SUMS'), 'w', encoding='utf-8', newline='\n').write('\n'.join(sorted(rows, key=lambda r: r.split('  ', 1)[1])) + '\n')


sums(PKG); CHK = os.path.join(PKG, 'source', 'w03p1_matcheck.py')
run = lambda pkg, rep: subprocess.run([sys.executable, CHK, pkg, ROOT, rep], capture_output=True, text=True, encoding='utf-8')
r = run(PKG, os.path.join(REP, 'matcheck-staging.json')); print(r.stdout[-2600:], r.stderr[-1200:], flush=True)
if r.returncode != 0:
    raise SystemExit('package check failed')


def edit_png(d, fn, fun):
    p = os.path.join(d, 'textures', fn); A = np.asarray(Image.open(p).convert('RGB')).copy(); Image.fromarray(fun(A)).save(p)


def m_orm(d):
    edit_png(d, 'T_W03_Rock_ORM.png', lambda A: (A.__setitem__((10, 10, 2), 40), A)[1]); return 'ormChannels'


def m_ogl(d):
    edit_png(d, 'T_W03_Regolith_N.png', lambda A: (A.__setitem__((Ellipsis, 1), 255 - A[..., 1]), A)[1]); return 'normalDirectX'


def m_seam(d):
    edit_png(d, 'T_W03_Rock_BC.png', lambda A: (A.__setitem__((slice(None), -1), A[:, 1024]), A)[1]); return 'tileEdges'


neg = {}
for name, fn in (('ormMetallicNonZero', m_orm), ('normalOpenGLGreen', m_ogl), ('brokenTileSeam', m_seam)):
    d = os.path.join(REP, 'neg-' + name)
    if os.path.exists(d):
        shutil.rmtree(d)
    shutil.copytree(PKG, d); want = fn(d); sums(d); rr = run(d, os.path.join(REP, 'neg-%s.json' % name))
    failed = [c['check'] for c in json.load(open(os.path.join(REP, 'neg-%s.json' % name), encoding='utf-8'))['checks'] if not c['ok']]
    neg[name] = {'exit': rr.returncode, 'failed': failed, 'expected': want, 'ok': rr.returncode == 1 and want in failed}; shutil.rmtree(d)
json.dump(neg, open(os.path.join(REP, 'negatives.json'), 'w', encoding='utf-8'), indent=1)
print('W03P1MAT_PACKAGE', 'files', sum(len(fs) for _, _, fs in os.walk(PKG)), 'SHA256SUMS', sha(os.path.join(PKG, 'SHA256SUMS')), {k: v['ok'] for k, v in neg.items()}, flush=True)
if not all(v['ok'] for v in neg.values()):
    raise SystemExit('a negative copy did not fail as expected: %s' % neg)
