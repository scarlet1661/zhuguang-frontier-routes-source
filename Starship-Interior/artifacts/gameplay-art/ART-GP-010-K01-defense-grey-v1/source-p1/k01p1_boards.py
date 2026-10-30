# ART-GP-010-P1-A (Claude): two CPU boards from the Cycles CPU material samples (k01p1_render.py) and the P1 data files: (1) K-01 material
# samples, T2 primary close / orbit and T1 comparison, stowed and deployed, with the four slots; (2) part / slot / LOD map with the held
# shells, the barrel_rest chamfer (LOD0 vs LOD1), decal candidates, sockets and budgets. Both say they are CPU design images, not Unreal / GPU.
# Usage: python k01p1_boards.py <source dir> <work dir> <font file (CJK)>
import sys, os, json
from PIL import Image, ImageDraw, ImageFont
SRC, WORK, FONT = sys.argv[1:4]
R = os.path.join(WORK, 'renders'); OUT = os.path.join(WORK, 'previews'); os.makedirs(OUT, exist_ok=True)
BIND = json.load(open(os.path.join(WORK, 'data', 'material-binding.json'), encoding='utf-8'))
PL = json.load(open(os.path.join(WORK, 'data', 'parts-lod.json'), encoding='utf-8'))
DEC = json.load(open(os.path.join(WORK, 'data', 'hazard-decals.json'), encoding='utf-8'))
CR = json.load(open(os.path.join(WORK, 'data', 'collision-reference.json'), encoding='utf-8'))
PU = json.load(open(os.path.join(WORK, 'data', 'pending-unlock.json'), encoding='utf-8'))
BG, FG, MUTED, ACC, WARN, GRID = (16, 18, 22), (232, 234, 238), (150, 156, 166), (96, 196, 220), (240, 170, 70), (52, 56, 64)
CAPTION = 'CPU 设计图（Cycles CPU 渲染，K-01 材质取导入清单的平均颜色/金属度/粗糙度），不是 Unreal / GPU 实机；12 个待工程壳体仍为 P0 几何，尚未精模'
_f = {}


def font(sz, bold=False):
    k = (sz, bold)
    if k not in _f:
        _f[k] = ImageFont.truetype(FONT.replace('msyh.ttc', 'msyhbd.ttc') if bold and os.path.isfile(FONT.replace('msyh.ttc', 'msyhbd.ttc')) else FONT, sz)
    return _f[k]


def canvas(w, h, title, sub):
    im = Image.new('RGB', (w, h), BG); d = ImageDraw.Draw(im)
    d.text((40, 26), title, font=font(34, True), fill=FG); d.text((40, 76), sub, font=font(19), fill=MUTED)
    d.text((40, h - 40), CAPTION, font=font(17), fill=MUTED)
    return im, d


def paste(im, d, name, x, y, w, label):
    s = Image.open(os.path.join(R, name + '.png')).convert('RGB'); h = round(s.height * w / s.width); im.paste(s.resize((w, h), Image.LANCZOS), (x, y))
    tw = d.textlength(label, font=font(18)); d.rectangle((x, y, x + tw + 16, y + 32), fill=(0, 0, 0)); d.text((x + 8, y + 4), label, font=font(18), fill=FG)
    return h


def srgb(c):
    return tuple(int(round(255 * (12.92 * v if v <= 0.0031308 else 1.055 * v ** (1 / 2.4) - 0.055))) for v in c)


ZH = {'armour': '装甲漆面', 'structure': '结构深色', 'machined': '机加工金属', 'recess': '密封/凹腔'}
# ---------------------------------------------------------------- board 1: material samples
im, d = canvas(2280, 1580, 'K-01 自卫炮塔 P1-A · K-01 材质样板（T2 主位 / T1 对照）',
               '复用 HullPaint / HullGraphite / TrimSteel / Seals 四个现有 MI，FBX 槽名即语义名（armour / structure / machined / recess），不新做贴图组；SafetyOrange 只作贴花候选，不进 FBX')
h = paste(im, d, 'close_T2_deployed', 40, 120, 1080, 'T2 主位 · 展开（贴花候选为示意薄片）')
paste(im, d, 'close_T2_stowed', 1160, 120, 1080, 'T2 主位 · 收纳')
y2 = 120 + h + 20
for i, (n, lab) in enumerate((('orbit_zoom_T2_deployed', 'T2 默认视角 · 展开'), ('orbit_zoom_T2_stowed', 'T2 默认视角 · 收纳'),
                              ('orbit_zoom_T1_deployed', 'T1 对照 · 展开'), ('orbit_zoom_T1_stowed', 'T1 对照 · 收纳'))):
    h2 = paste(im, d, n, 40 + i * 555, y2, 535, lab)
y3 = y2 + h2 + 18
for i, s in enumerate(BIND['slots']):
    x = 40 + i * 450; c = s['cpuSample']
    d.rectangle((x, y3, x + 54, y3 + 54), fill=srgb(c['baseColor']), outline=GRID)
    d.text((x + 66, y3 - 2), '%s · %s（%s）' % (s['slot'], s['k01Name'], ZH[s['slot']]), font=font(19, True), fill=FG)
    d.text((x + 66, y3 + 26), '%s  金属 %.2f  粗糙 %.2f' % (s['asset'].rsplit('/', 1)[-1], c['metallic'], c['roughness']), font=font(16), fill=MUTED)
hz = BIND['hazard']; x = 40 + 4 * 450
d.rectangle((x, y3, x + 54, y3 + 54), fill=srgb((0.86, 0.36, 0.07)), outline=GRID)
d.text((x + 66, y3 - 2), 'SafetyOrange 贴花候选', font=font(19, True), fill=WARN)
d.text((x + 66, y3 + 26), '%s，非几何槽' % hz['existingAsset'].rsplit('/', 1)[-1], font=font(16), fill=MUTED)
pt = BIND['perAssembledTurret']
d.text((40, y3 + 70), '每座炮塔不透明槽：T1 %d / T2 %d（上限 %d）；各 FBX 只含用到的槽；船体为中性灰参考（导入网格不带逐面 K-01 材质）。' % (pt['T1']['count'], pt['T2']['count'], pt['T1']['max']),
       font=font(18), fill=FG)
im.save(os.path.join(OUT, 'K01P1-1-materials-T2-T1.png'))
# ---------------------------------------------------------------- board 2: parts / slots / LOD / decals
im, d = canvas(2280, 1010, 'K-01 自卫炮塔 P1-A · 分件、材质职责、LOD 与待解锁',
               '12 个待工程壳体三档 LOD 逐点复用 P0（未细化、未减面）；只有 barrel_rest 在 LOD0 做 0.5 cm 倒角，包络/轴心/碰撞意图不变')
h = paste(im, d, 'rest_LOD0', 40, 120, 520, 'barrel_rest LOD0 · 0.5 cm 倒角')
paste(im, d, 'rest_LOD1', 580, 120, 520, 'LOD1/LOD2 · P0 盒体')
y = 120 + h + 20
d.text((40, y), '碰撞：沿用 MAIN249 已验收的 staging-p0-collision-fix（T2 %d 个 ≤ %d，T1 %d 个仅对照）' %
       (CR['budget']['T2']['shapes'], CR['budget']['T2']['max'], CR['budget']['T1']['shapes']), font=font(17), fill=FG)
y += 28
d.text((40, y), '倒角后 barrel_rest：网格点未覆盖 %d，最大外扩 %.3f cm（≤0.50）' % (CR['p1Change']['lod0LatticeUncoveredTol0.10'], CR['p1Change']['maxOutwardExcessCm']),
       font=font(17), fill=FG)
y += 34
d.text((40, y), '贴花候选（只交定位，Codex 适配贴花材质）：', font=font(19, True), fill=WARN); y += 32
for dc in DEC['decals']:
    d.text((60, y), '%s · %s · 中心(yaw, UE) %s · %g×%g cm' % (dc['id'], dc['shell'], dc['centreYawUe'], *dc['sizeCm']), font=font(16), fill=FG); y += 26
y += 10
d.text((40, y), '炮口插槽（只在 SM_K01Def_barrels_LOD0）：', font=font(19, True), fill=ACC); y += 32
for n, v in PL['sockets'].items():
    d.text((60, y), 'SOCKET_%s · UE %s · 旋转 identity（+X 沿炮管）' % (n, v['ue']), font=font(16), fill=FG); y += 26
y += 10
d.text((40, y), '三角面 / 每座（上限 12000 / 6000 / 2400）：', font=font(19, True), fill=ACC); y += 32
for key, v in PL['totalsPerAssembledTurret'].items():
    d.text((60, y), '%s：LOD0 %d · LOD1 %d · LOD2 %d' % (key, v['LOD0'], v['LOD1'], v['LOD2']), font=font(16), fill=FG); y += 26
d.text((60, y), 'LOD1 = LOD2：待工程壳体不得减面；切换阈值由 Codex 实机决定。', font=font(16), fill=MUTED)
rows = [('壳体', '部件', '主槽', '次槽', 'LOD0', 'LOD1 / LOD2', '待定')]
for part in PL['parts']:
    if part['part'] == 'base_T2':
        continue
    for s in part['shells']:
        rows.append((s['shell'], part['partId'], s['role'], '/'.join(s['secondary']) or '-', 'P0' if s['held'] else '倒角 0.5', 'P0' if s['held'] else 'P0 盒体',
                     ', '.join(s['heldBy']) or '无'))
x0, y0, widths = 1140, 120, (190, 100, 130, 110, 110, 150, 300)
for i, r in enumerate(rows):
    cx = x0
    for c, w in zip(r, widths):
        col = ACC if i == 0 else (WARN if c in ('倒角 0.5', 'P0 盒体') else FG)
        d.text((cx, y0), str(c), font=font(17, i == 0), fill=col); cx += w
    y0 += 34
y0 += 16
d.text((x0, y0), '待解锁（工程结论前保持 P0 几何）：', font=font(19, True), fill=WARN); y0 += 32
for it in PU['items']:
    d.text((x0 + 20, y0), '%s：%s' % (it['id'], ', '.join(it['affects'])), font=font(16), fill=FG); y0 += 26
d.text((x0, y0 + 10), '底座分 T1 / T2 两个文件，plinth / race 角色相同；表中只列一次。', font=font(16), fill=MUTED)
im.save(os.path.join(OUT, 'K01P1-2-parts-lod-decals.png'))
print('K01P1_BOARDS_OK', flush=True)
