# ART-OPT-03 (Claude, MAIN377 nextAuthor): one-page style-role comparison of three existing items - a physical cargo label (GP-002 atlas),
# a static sign (UI-01 b3 geometry preview) and the screen workbench controls (WayfarerWorkbenchColors.h) - plus a short source / advice
# table. Read-only: the three sources are the receipt's sourceIdentities (SHA checked); two supplementary files from the same frozen packages
# (GP-002 uv-table.json, b3 signs-b3.json) give exact cell / sign sizes. Colours are NOT measured against each other across surfaces: the
# atlas is an sRGB texture on a lit surface, the sign preview is a geometry render (not lighting), the workbench values are display-space
# sRGB converted once to linear at the Slate boundary. Writes <work>/o3-样式职责对照.png and <work>/data/sources.json.
# Usage: python o3c_build.py <游戏 root> <work dir>
import sys, os, re, json, hashlib
import numpy as np
from PIL import Image, ImageDraw, ImageFont
ROOT, W = sys.argv[1:3]
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
rel = lambda p: os.path.relpath(p, ROOT).replace('\\', '/')
UL = os.path.join(ROOT, 'Starship-Unreal-Lab'); GA = os.path.join(ROOT, 'Starship-Interior', 'artifacts', 'gameplay-art')
# ---- task identity: MAIN377 is the top and its Claude ask is unchanged; the receipt's nextAuthor names the sources ----
AR = os.path.join(UL, 'Docs', 'ArtRequests.md'); art = open(AR, encoding='utf-8').read(); heads = [l for l in art.splitlines() if l.startswith('## ')]
assert heads[0].startswith('## MAIN377') and heads[1].startswith('## MAIN376'), heads[:2]
ask = art[art.index(heads[0]):art.index(heads[1])]
for w_ in ('等待工程期间只做OPT-03的一页样式职责对照，另目录ART-OPT-03-visual-consistency-v1/work/', '最多三例', '若确无冲突写“无需改动”结束',
           '不能拿旧FreightTheme替代', 'Slate显示色与受真实灯光影响的三维牌面不可直接比较', '不新增字体、图案、贴图或模型'):
    assert w_ in ask, ('MAIN377 ask changed: read it first', w_)
RC = os.path.join(UL, 'Docs', 'ArtContracts', 'ART-NEED-06-recognition-main377-review.json'); NA = json.load(open(RC, encoding='utf-8'))['nextAuthor']
assert NA['secondaryId'] == 'OPT-03' and NA['output'] == 'Starship-Interior/artifacts/gameplay-art/ART-OPT-03-visual-consistency-v1/work/'
ID = {s['id']: s for s in NA['sourceIdentities']}
for s in ID.values(): assert sha(s['path']) == s['sha256'], s['id']
SUP = {'uvTable': os.path.join(GA, 'ART-GP-002-cargo-labels', 'staging', 'data', 'uv-table.json'),
       'signsB3': os.path.join(GA, 'ART-UI-01-interface-rebuild-v1', 'staging-b3', 'data', 'signs-b3.json')}
for k, (d_, f_) in {'uvTable': (os.path.join(GA, 'ART-GP-002-cargo-labels', 'staging'), 'data/uv-table.json'),
                    'signsB3': (os.path.join(GA, 'ART-UI-01-interface-rebuild-v1', 'staging-b3'), 'data/signs-b3.json')}.items():
    L = dict(l.split(None, 1)[::-1] for l in open(os.path.join(d_, 'SHA256SUMS.txt'), encoding='utf-8').read().splitlines() if l.strip())
    assert L[f_] == sha(SUP[k]), k                                   # supplementary files match their frozen package lists
U = json.load(open(SUP['uvTable'], encoding='utf-8')); SG = json.load(open(SUP['signsB3'], encoding='utf-8'))
# ---- example 1: physical cargo label, P3.parts as delivered ----
ATL = Image.open(ID['GP002atlas']['path']).convert('RGB'); cell = U['cells']['P3.parts']; x0, y0, x1, y1 = cell['rect_px']; PX = U['pxPerCm']
lab = ATL.crop((x0, y0, x1, y1)); ic = cell['zones_px']['iconCell']
m = np.asarray(ATL.crop(tuple(ic)), float).mean(2) > 128
def stroke(mask):
    a = mask.astype(np.int8); A = a.sum(); P = np.abs(np.diff(np.pad(a, 1), axis=0)).sum() + np.abs(np.diff(np.pad(a, 1), axis=1)).sum(); return 2.0 * A / max(P, 1)
sw = stroke(m); icw = ic[2] - ic[0]
E1 = {'stroke_cm': round(sw / PX, 2), 'strokeShare': round(sw / icw, 3), 'iconCell_cm': round(icw / PX, 1), 'margin_cm': round((ic[1] - y0) / PX, 2),
      'band_cm': round((cell['zones_px']['colourBand'][2] - cell['zones_px']['colourBand'][0]) / PX, 2), 'textSafe_cm': [round((cell['zones_px']['textSafe'][2] - cell['zones_px']['textSafe'][0]) / PX, 1), round((cell['zones_px']['textSafe'][3] - cell['zones_px']['textSafe'][1]) / PX, 1)],
      'plate': U['colours_sRGB']['plate'], 'icon': U['colours_sRGB']['icon'], 'bandParts': U['colours_sRGB']['bands']['parts'], 'bandMedicine': U['colours_sRGB']['bands']['medicine']}
# ---- example 2: static sign, 03 货舱 (b3 geometry preview, right column = b3) ----
SIGN = Image.open(ID['B3signs']['path']).convert('RGB'); s2 = SIGN.crop((628, 1003, 1205, 1094))
cs = next(s for s in SG['signs'] if s['name'] == 'SIGN_CargoHeader'); ln = cs['layout']['lines'][0]
HH = sorted(l_.get('hanHeight_mm') for s in SG['signs'] if s.get('layout') for l_ in s['layout']['lines'] if l_.get('hanHeight_mm'))
ZONE = {s['name']: (s['layout']['lines'][0]['text'], s['layout']['lines'][0]['ink'].replace('MI_Sign_Ink', '')) for s in SG['signs'] if s['name'] in ('SIGN_ServiceHeader', 'SIGN_CargoHeader', 'SIGN_Airlock', 'SIGN_FlightDoor', 'SIGN_HabitatHeader')}
E2 = {'plate_mm': cs['layout']['plate_mm'][:2], 'han_mm': ln['hanHeight_mm'], 'textShareOfPlateHeight': round(ln['hanHeight_mm'] / cs['layout']['plate_mm'][1], 2),
      'font': ln['font'], 'ink': ln['ink'], 'plateSlot': cs['slots'][0], 'hanRange_mm': [HH[0], HH[-1]], 'zoneInks': ZONE}
# ---- example 3: screen workbench controls ----
H = open(ID['workbenchColors']['path'], encoding='utf-8').read()
NAMED = dict(re.findall(r'(\w+)=SRGB\(TEXT\("([0-9a-fA-F]{6})"\)\)', H))
ROLE3 = [('Amber', '主确认按钮底色（Confirm）'), ('OnAmber', '主确认按钮上的字'), ('Good', '收益 / 有利'), ('Loss', '亏损 / 不利'),
         ('Text', '主字'), ('Secondary', '次字'), ('Muted', '弱字'), ('Rule', '1 px 分隔线 / 边线'), ('Disabled', '停用')]
E3 = {'swatches': [(k, NAMED[k], r) for k, r in ROLE3], 'actionFill': '142024e6', 'actionStroke': '4e6c72', 'border_px': 1,
      'note': 'display-space sRGB hex, converted once at the Slate boundary; spacing and type size are not in this file'}
# ---- page ----
FONTS = os.path.join(ROOT, 'Starship-Interior', 'artifacts', 'freight-art-v132', 'fonts', 'HarmonyOS_Sans_SC', 'HarmonyOS_Sans_SC_%s.ttf')
F = lambda w, px: ImageFont.truetype(FONTS % w, int(px))
BG, INK, SUB, DIM, ACC = (14, 18, 22), (232, 238, 236), (176, 190, 190), (112, 128, 132), (94, 211, 197)
BW = 2100; im = Image.new('RGB', (BW, 2000), BG); d = ImageDraw.Draw(im)
def T(xy, s, w='Regular', px=17, col=INK): d.text(xy, s, font=F(w, px), fill=col)
T((40, 26), 'ART-OPT-03 样式职责对照（只读，三例；MAIN377）', 'Medium', 28)
T((40, 68), '三类表面各有职责，颜色来自不同显示空间：货签是受光照的 sRGB 贴图，标牌图是几何对照（非真实光照），工作台是 Slate 显示色。下面只比职责和可沿用的数值，不把三者当同一种颜色测量。', 'Regular', 16, SUB)
COLX = [40, 730, 1420]; top = 120
T((COLX[0], top), '① 物理货签 · GP-002 P3 端面（配件单元，图集原尺寸）', 'Medium', 19)
T((COLX[1], top), '② 静态标牌 · b3「03 货舱」（几何对照图截取）', 'Medium', 19)
T((COLX[2], top), '③ 屏幕控件 · 三工作台颜色（WayfarerWorkbenchColors.h）', 'Medium', 19)
im.paste(lab.resize((600, 400), Image.LANCZOS) if lab.size != (600, 400) else lab, (COLX[0], top + 40))
im.paste(s2, (COLX[1], top + 40 + 150))
yy = top + 40
for k, hexv, r in E3['swatches']:
    rgb = tuple(int(hexv[i:i + 2], 16) for i in (0, 2, 4)); d.rectangle((COLX[2], yy, COLX[2] + 90, yy + 34), fill=rgb, outline=(60, 74, 78))
    T((COLX[2] + 104, yy + 6), '%s  #%s  %s' % (k, hexv.lower(), r), 'Regular', 15, SUB); yy += 44
d.rectangle((COLX[2], yy + 6, COLX[2] + 90, yy + 40), fill=(0x14, 0x20, 0x24), outline=(0x4e, 0x6c, 0x72)); T((COLX[2] + 104, yy + 12), '普通操作：底 #142024（90%）+ 1 px 边 #4e6c72', 'Regular', 15, SUB)
y = max(top + 40 + 430, yy + 70)
def block(x, title, rows):
    yy = y; T((x, yy), title, 'Medium', 17, ACC); yy += 30
    for a, b in rows: T((x, yy), a, 'Medium', 15, INK); T((x + 92, yy), b, 'Regular', 15, SUB); yy += 26
    return yy
b1 = block(COLX[0], '可沿用', [('线重', '图标线宽约 %.2f cm，占图标格 %.3f' % (E1['stroke_cm'], E1['strokeShare'])),
                                ('留白', '边距 %.2f cm；图标格 %.0f cm 见方；色条 %.1f cm' % (E1['margin_cm'], E1['iconCell_cm'], E1['band_cm'])),
                                ('字级', '运行时文字区 %.1f × %.1f cm（契约 em ≤ 3.6 cm）' % tuple(E1['textSafe_cm'])),
                                ('颜色', '暗底 + 亮图标；色条 = 货类（辅助），配件为琥珀'),
                                ('职责', '认货类（图标形状为主），近处确认名称 / 件数')])
b2 = block(COLX[1], '可沿用', [('线重', 'HarmonyOS Sans SC Bold 字形本身，无图标'),
                                ('留白', '牌 %d × %d mm，汉字高 %.1f mm，占牌高 %.0f%%' % (E2['plate_mm'][0], E2['plate_mm'][1], E2['han_mm'], E2['textShareOfPlateHeight'] * 100)),
                                ('字级', '全部标牌汉字高 %.1f–%.1f mm（b3 按读者机位核过）' % tuple(E2['hanRange_mm'])),
                                ('颜色', '区名墨色：维修区青、货舱琥珀、气闸浅青、驾驶舱 / 生活区白'),
                                ('职责', '标位置和名称；不显示状态或会变的数字')])
b3 = block(COLX[2], '可沿用', [('线重', '控件与面板 1 px 边线（Rule）'),
                                ('留白 / 字级', '不在本文件（颜色源只管颜色）'),
                                ('颜色', '琥珀 = 主确认；青 = 收益；珊瑚 = 亏损；字三级'),
                                ('职责', '操作和会变的读数')])
y = max(b1, b2, b3) + 30
d.line((40, y, BW - 40, y), fill=(40, 52, 56)); y += 20
T((40, y), '同色不同义是否构成冲突（按职责判断，不按测色）', 'Medium', 20); y += 38
ROWS = [('琥珀', '屏幕 = 主确认按钮；标牌 = 「03 货舱」区名；货签 = 配件色条', '三者在不同表面、不同用途；牌面和货签不会被当成按钮', '无冲突，各自沿用'),
        ('青', '屏幕 Good = 收益；标牌青墨 = 「04 维修区」区名', '屏幕读数与墙面区名不同时出现在同一处', '无冲突'),
        ('珊瑚 / 红', '屏幕 Loss = 亏损；货签药品色条为红', '色条只作辅助、远处不足 1 px（NEED-06）', '无冲突'),
        ('线重', '货签图标约 %.2f cm（实物）；屏幕 1 px 边线' % E1['stroke_cm'], '单位和读者距离都不同，不必统一成一个数', '各自沿用'),
        ('字级', '标牌汉字 20.5–64 mm；货签运行时文字按契约；屏幕字号在别处', '三者读距不同，按各自规范', '各自沿用')]
CX = [40, 200, 900, 1620]
for i, h_ in enumerate(('项目', '三处的用法', '为什么不冲突', '结论')): T((CX[i], y), h_, 'Medium', 16, ACC)
y += 30
for r in ROWS:
    for i, c in enumerate(r): T((CX[i], y), c, 'Regular', 15, INK if i in (0, 3) else SUB)
    y += 28
y += 20
T((40, y), '结论：无需改动。三类表面职责清楚，颜色与字级各按自己的显示空间和读距工作；本轮不新增字体、图案、贴图或模型，也不改任何已交资源。', 'Medium', 19, INK); y += 34
T((40, y), '以后新做时沿用上表数值即可；只有原生实拍出现具体混淆（例如矿料 / 配件斜看），才另目录做对应的最小修正。', 'Regular', 16, SUB); y += 40
im = im.crop((0, 0, BW, y + 10)); os.makedirs(os.path.join(W, 'data'), exist_ok=True)
im.save(os.path.join(W, 'o3-样式职责对照.png'))
json.dump({'task': 'MAIN377 nextAuthor OPT-03', 'artRequests': {'path': rel(AR), 'sha256': sha(AR), 'top': heads[0][3:]}, 'receipt': {'path': rel(RC), 'sha256': sha(RC)},
           'sourceIdentities': [{'id': s['id'], 'path': rel(s['path']), 'sha256': s['sha256'], 'role': s['role']} for s in ID.values()],
           'supplementary': {k: {'path': rel(v), 'sha256': sha(v), 'why': {'uvTable': 'exact cell / zone pixels of the same GP-002 package', 'signsB3': 'exact sign sizes / inks of the same b3 package'}[k]} for k, v in SUP.items()},
           'crops': {'GP002atlas': {'cell': 'P3.parts', 'rect_px': [x0, y0, x1, y1]}, 'B3signs': {'sign': 'SIGN_CargoHeader (b3 column)', 'rect_px': [628, 1003, 1205, 1094]}},
           'example1': E1, 'example2': E2, 'example3': E3, 'conflicts': [dict(zip(('item', 'uses', 'why', 'result'), r)) for r in ROWS], 'result': '无需改动'},
          open(os.path.join(W, 'data', 'sources.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('O3C_OK', im.size, 'stroke %.2f cm share %.3f' % (E1['stroke_cm'], E1['strokeShare']), 'zones', ZONE)
