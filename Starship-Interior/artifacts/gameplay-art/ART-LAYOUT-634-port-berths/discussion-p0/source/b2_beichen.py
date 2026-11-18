# MAIN634 backup (read only): which outer faces of 北辰 (outer_hub) could take an independent hangar door, and where a real passage reaches
# the public service hall today. Measured = Content/World428/Data/assembly.json bounds (placed rows, site-local UE m) and the frozen interior
# layout ART-WORLD-05-station-interior-v1/staging-p0 (spaces re-emitted unchanged by the installed MAIN559 interior). Nothing is proposed as geometry.
# Usage: python b2_beichen.py <work dir>
import sys, os, json, hashlib, numpy as np
from PIL import Image, ImageDraw, ImageFont
WD = sys.argv[1]; GAME = r'C:\Users\A\Documents\ChatGPT\游戏'; ASM = os.path.join(GAME, 'Starship-Unreal-Lab', 'Content', 'World428', 'Data', 'assembly.json')
W05 = os.path.join(GAME, 'Starship-Interior', 'artifacts', 'gameplay-art', 'ART-WORLD-05-station-interior-v1', 'staging-p0'); sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
F = lambda s: ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', s)
rows = [p for p in json.load(open(ASM, encoding='utf-8-sig'))['pieces'] if p['site'] == 'outer_hub']
B = {p['id'].split('/')[1]: (np.array(p['boundsUeCm']) / 100.0, p['asset'].split('/')[-1]) for p in rows}
MK = json.load(open(os.path.join(W05, 'data', 'markers.json'), encoding='utf-8'))
# interior spaces (site-local UE m, floor z -1.65) as given by the frozen W05 P0 layout (README / markers; same boxes in the installed MAIN559 interior)
SP = {'connector 连接廊': (-2.4, 2.4, 60.0, 85.0), 'airlock 气闸': (-2.5, 2.5, 85.21, 89.89), 'spine 内廊': (-2.0, 2.0, 90.11, 98.8), 'hall 公共服务大厅': (-10.0, 10.0, 99.0, 112.0)}
def box(k): b = B[k][0]; return (b[0][0], b[1][0], b[0][1], b[1][1])
T = box('006'); SPN = box('004')
def gap(a, b, axis):                                                       # free space between two boxes along x (0) or y (1)
    return round((b[0] - a[1]) if axis == 0 else (b[2] - a[3]), 2)
FACES = [
 {'id': 'S0', 'face': '航站楼南面（连接廊口）', 'segment': [(-2.4, 82.0), (2.4, 82.0)], 'passage': True,
  'facts': '现有通道：泊位边 y 60 → 连接廊 → 气闸 → 内廊 → 大厅；主线 48.3 m（W05 markers）。这是现在唯一真正接到公共服务大厅的门。', 'room': 'opens onto the shared berth apron (deck y 60..82)'},
 {'id': 'S1', 'face': '航站楼南面，连接廊两侧', 'segment': [(T[0], 82.0), (-2.4, 82.0)], 'passage': False,
  'facts': '面向泊位前的 22 m 甲板，空间够放门；但门后是航站楼壳体侧块，大厅南墙（y 99）只在 x ±2.5 有气闸内廊口，需新走廊约 17 m。开向同一泊位前坪，不是独立进近方向。', 'room': 'apron 22 m deep'},
 {'id': 'W', 'face': '航站楼西面', 'segment': [(T[0], T[2]), (T[0], T[3])], 'passage': False, 'gapTo': ('reuse00', 0),
  'facts': '外侧紧贴储罐组 reuse00；门后是 22 m 壳体侧块，大厅西墙无门。'},
 {'id': 'E', 'face': '航站楼东面', 'segment': [(T[1], T[2]), (T[1], T[3])], 'passage': False, 'gapTo': ('reuse02', 0),
  'facts': '外侧紧贴堆场 reuse02；大厅东墙只有补给窗（4 × 1.5 m，窗台 1 m），不是通道。'},
 {'id': 'N', 'face': '主脊北面', 'segment': [(SPN[0], SPN[3]), (SPN[1], SPN[3])], 'passage': False, 'gapTo': ('reuse03', 1),
  'facts': '外侧紧贴生活舱 reuse03；室内到航站楼后墙 y 116.1 为止，主脊 004 没有室内。'},
 {'id': 'C', 'face': '主脊顶上三座货舱 009–011', 'segment': [(-34.0, 129.0), (34.0, 129.0)], 'passage': False,
  'facts': '主脊顶上已有三座 20 × 12 m 货舱模块（z 15–28 m）；与大厅没有室内连接。'},
 {'id': 'SA', 'face': '南侧补给臂 002 / 南甲板', 'segment': [(-72.0, -64.5), (15.0, -64.5)], 'passage': False,
  'facts': '在泊位另一侧，集装箱与储罐区；离大厅 160 m 以上，中间只有泊位坪。'}]
for f in FACES:
    if 'gapTo' in f:
        k, ax = f['gapTo']; o = box(k); a = T if f['id'] in ('W', 'E') else SPN
        g = gap(o, a, 0) if f['id'] == 'W' else gap(a, o, 0) if f['id'] == 'E' else gap(a, o, 1)
        f['clearToNeighbourM'] = g; f['neighbour'] = '%s %s' % (k, B[k][1])
# ---- plan
S = 3.2; X0, X1, Y0, Y1 = -150, 125, -140, 245; W, H = int((X1 - X0) * S), int((Y1 - Y0) * S)
im = Image.new('RGB', (W, H), (40, 44, 48)); d = ImageDraw.Draw(im, 'RGBA'); P = lambda x, y: ((x - X0) * S, (y - Y0) * S)
def R(b, fill, outline=None, w=1): d.rectangle([P(b[0], b[2]), P(b[1], b[3])], fill=fill, outline=outline, width=w)
for k in ('007', '008'): R(box(k), (66, 70, 74))
R((-70, 70, -60, 60), (80, 84, 88), (200, 200, 200), 2)
for k, (b, a) in B.items():
    if k in ('007', '008', '001') or 'Buoy' in a or 'SolarBoom' in a: continue
    c = (150, 120, 70, 200) if k.startswith('reuse') else (120, 128, 136, 230) if 'Container' not in a else (110, 90, 60, 200)
    R(box(k), c, (20, 20, 20))
for name, s in SP.items(): R(s, (64, 220, 200, 110), (64, 220, 200), 1)
f12, f14 = F(13), F(16)
LB = {'006': '航站楼 006', '004': '主脊 004', '003': '塔 003', '002': '补给臂 002', 'reuse00': '储罐 reuse00', 'reuse02': '堆场 reuse02', 'reuse03': '生活舱 reuse03', 'reuse01': '储罐 reuse01', 'reuse06': '服务舱 reuse06'}
for k, t in LB.items(): b = box(k); d.text(P(b[0] + 1, b[2] + 1), t, font=f12, fill=(235, 235, 235))
d.text(P(-12, 104), '公共服务大厅', font=f12, fill=(10, 30, 30)); d.text(P(-60, -10), '泊位坪 140 × 120 m', font=f14, fill=(230, 230, 230))
for f in FACES:
    (xa, ya), (xb, yb) = f['segment']; col = (60, 230, 120) if f['passage'] else (240, 90, 80)
    d.line([P(xa, ya), P(xb, yb)], fill=col, width=7 if f['passage'] else 5)
    if f['id'] == 'S1': d.line([P(2.4, 82.0), P(T[1], 82.0)], fill=col, width=5)
    mx, my = (xa + xb) / 2, (ya + yb) / 2; off = {'S0': (3, -9), 'S1': (-6, -9), 'W': (-14, 0), 'E': (2, 0), 'N': (0, 2), 'C': (38, -4), 'SA': (0, -9)}[f['id']]
    d.text(P(mx + off[0], my + off[1]), f['id'], font=f14, fill=col)
d.line([P(0, 60), P(0, 108.3)], fill=(60, 230, 120), width=2)
for x in range(-140, 121, 20): d.text(P(x, Y0 + 1), str(x), font=f12, fill=(200, 200, 200))
for y in range(-120, 241, 20): d.text(P(X0 + 1, y), str(y), font=f12, fill=(200, 200, 200))
for m in range(0, 50, 10): d.line([P(X1 - 58 + m, Y1 - 6), P(X1 - 48 + m, Y1 - 6)], fill=(255, 255, 255) if m % 20 == 0 else (120, 120, 120), width=4)
d.text(P(X1 - 58, Y1 - 12), '0      20      40 m', font=f12, fill=(255, 255, 255))
SW = W + 40 + 760; SH = H + 90; sh = Image.new('RGB', (SW, SH), (18, 24, 28)); e = ImageDraw.Draw(sh)
e.text((20, 14), '北辰补给站 · 独立库门位置盘点（只读）', font=F(26), fill=(240, 240, 240)); e.text((20, 52), '俯视，场地局部 UE 米（x 向右 = 船首，向下 = +Y）；绿 = 现有通道接到公共服务大厅，红 = 没有通道', font=F(15), fill=(170, 180, 186))
sh.paste(im, (20, 80)); y = 90; x0 = W + 40
for f in FACES:
    col = (60, 230, 120) if f['passage'] else (240, 90, 80)
    e.text((x0, y), '%s  %s' % (f['id'], f['face']), font=F(18), fill=col); y += 28
    t = f['facts'] + ('（外侧净空 %.1f m，实测）' % f['clearToNeighbourM'] if 'clearToNeighbourM' in f else '')
    line = ''
    for ch in t:
        line += ch
        if e.textlength(line, font=F(15)) > 720: e.text((x0, y), line, font=F(15), fill=(206, 212, 216)); y += 22; line = ''
    if line: e.text((x0, y), line, font=F(15), fill=(206, 212, 216)); y += 22
    y += 12
def wrap(txt, yy, size, col, width=720):
    line = ''
    for ch in txt:
        line += ch
        if e.textlength(line, font=F(size)) > width: e.text((x0, yy), line, font=F(size), fill=col); yy += size + 7; line = ''
    if line: e.text((x0, yy), line, font=F(size), fill=col); yy += size + 7
    return yy
y = wrap('结论：现在只有 S0 一处门真正通到公共服务大厅。西、东、北三面外侧只剩 4–5 m，放不下船；要给独立库门，需要先挪开储罐 / 堆场 / 生活舱之一，并给大厅另开门和走廊——这属于布局决定，交工程和用户确认。', y + 10, 15, (240, 240, 240))
wrap('数据：%s（%s…）；室内 = ART-WORLD-05 staging-p0（markers %s…）' % ('Content/World428/Data/assembly.json', sha(ASM)[:12], sha(os.path.join(W05, 'data', 'markers.json'))[:12]), y + 14, 13, (150, 160, 166))
sh.save(os.path.join(WD, 'beichen-hangar-door-survey.png'))
INV = {'task': 'MAIN634 backup (read only)', 'frame': 'outer_hub site-local UE metres; +X ship forward, +Y right, +Z up; origin = docked ship origin',
       'sources': {'assembly': {'path': 'Starship-Unreal-Lab/Content/World428/Data/assembly.json', 'sha256': sha(ASM)}, 'interiorMarkers': {'path': 'Starship-Interior/artifacts/gameplay-art/ART-WORLD-05-station-interior-v1/staging-p0/data/markers.json', 'sha256': sha(os.path.join(W05, 'data', 'markers.json'))}},
       'interiorSpacesM': SP, 'mainWalkM': MK['walkPaths']['lengthsCm']['main'] / 100.0, 'faces': FACES,
       'placedBoundsM': {k: {'asset': a, 'min': b[0].round(2).tolist(), 'max': b[1].round(2).tolist()} for k, (b, a) in B.items()}}
json.dump(INV, open(os.path.join(WD, 'beichen-inventory.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
print(json.dumps([{k: f.get(k) for k in ('id', 'passage', 'clearToNeighbourM', 'neighbour')} for f in FACES], ensure_ascii=False)); print(sh.size)
