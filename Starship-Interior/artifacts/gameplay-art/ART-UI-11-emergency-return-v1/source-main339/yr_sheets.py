# ART-UI-11 p1r1 · 启明港船坞读数改正 (Claude): one labelled review board - for each of the 9 shipyard frames, the p1 frame (as shipped:
# UI-10 original or staging-p1/player) above the corrected p1r1 frame, cropped to the strings that changed (1080p). Player frames stay
# unannotated (player/); the per-frame full-size diff maps are in diff/. Usage: python yr_sheets.py <游戏 root> <work dir>
import sys, os, json
from PIL import Image, ImageDraw, ImageFont
ROOT, W = sys.argv[1:3]
FONTS = os.path.join(ROOT, 'Starship-Interior', 'artifacts', 'freight-art-v132', 'fonts', 'HarmonyOS_Sans_SC', 'HarmonyOS_Sans_SC_%s.ttf')
font = lambda w, px: ImageFont.truetype(FONTS % w, int(px))
BG, INK, SUB, DIM, ACC, AMB, MAG = (14, 18, 22), (232, 238, 236), (170, 186, 186), (110, 126, 130), (94, 211, 197), (255, 181, 71), (255, 60, 200)
def T(d, xy, s, w='Regular', px=18, col=INK): d.text(xy, s, font=font(w, px), fill=col)
Y = json.load(open(os.path.join(W, 'data', 'yardflow.json'), encoding='utf-8')); A = json.load(open(os.path.join(W, 'data', 'audit.json'), encoding='utf-8'))
MID, RIGHT, SC = (340, 118, 1214, 322), (1230, 118, 1886, 322), 0.6           # down to the 备件柜 row, so the locker count is in view
mw, mh = int((MID[2] - MID[0]) * SC), int((MID[3] - MID[1]) * SC); rw = int((RIGHT[2] - RIGHT[0]) * SC)
LW, RH = 330, 2 * mh + 44
im = Image.new('RGB', (LW + mw + 24 + rw + 40, 190 + 9 * RH + 60), BG); d = ImageDraw.Draw(im)
T(d, (30, 24), 'ART-UI-11 p1r1 · 启明港船坞：进港读数改正（1080p，上 = p1 原样，下 = 改正后）', 'Medium', 28)
T(d, (30, 70), '本流程从截击直接返港：右推进实测 0.6666（Drive336）→ 显示 67%，途中未临修 → 「受损」。p1 沿用 UI-10 A 线存档的左推进 69%（B 线 39%）。', 'Regular', 17, SUB)
T(d, (30, 98), '只改受影响的字串：左推进机组 → 右推进机组、左推进舱装甲 → 右推进舱装甲、限功 69% / 受损 39% → 受损 67%、左推进已彻修 → 右推进已彻修。', 'Regular', 17, SUB)
T(d, (30, 126), '备件柜、余额、报价行、按钮和失败原因不动；其余像素与 p1 逐像素相同（逐帧全尺寸差异图在 diff/）。', 'Regular', 17, SUB)
y = 170
for f in A['frames']:
    nk = f['p1r1']; before = Image.open(os.path.join(ROOT, f['p1Path'])).convert('RGB'); after = Image.open(os.path.join(W, 'correction', nk + '-1080.png')).convert('RGB')
    img = Y['images'][nk + '-1080.png']; b, a = f['before'], f['after']
    T(d, (30, y + 4), nk, 'Medium', 22, ACC); T(d, (30, y + 36), '原 ' + f['p1'], 'Regular', 15, DIM)
    T(d, (30, y + 62), '侧 %s → %s　出力 %s → %s' % (b['side'], a['side'], b['output'], a['output']), 'Regular', 15, SUB)
    T(d, (30, y + 86), '柜 %s → %s　余额 %s' % (b['kits'], a['kits'], b['balance'] if not isinstance(b['balance'], str) else '留空'), 'Regular', 15, SUB)
    T(d, (30, y + 110), '改动 %d 像素，字串框外 %d' % (img['changedPx'], img['changedOutsideStrings']), 'Regular', 15, AMB if img['changedOutsideStrings'] else SUB)
    for j, (box, w_) in enumerate(((MID, mw), (RIGHT, rw))):
        x = LW + j * (mw + 24)
        for i, src in enumerate((before, after)):
            im.paste(src.crop(box).resize((w_, mh), Image.LANCZOS), (x, y + i * (mh + 6)))
        ch = [c for c in img['changedStrings'] if c['tag'].startswith('mid' if j == 0 else 'right')]
        if not ch: d.rectangle((x, y, x + w_ - 1, y + 2 * mh + 5), outline=(40, 52, 56)); T(d, (x + 8, y + 2 * mh + 10), '右栏无改动' if j else '', 'Regular', 14, DIM)
        else: T(d, (x + 8, y + 2 * mh + 10), '　'.join('%s → %s' % (c['before'], c['after']) for c in ch), 'Regular', 14, MAG)
    y += RH
T(d, (30, y + 14), '玩家图不带标注：correction/yr-*-720.png、-1080.png（9 × 2 张）。p1 原图与 UI-10 原图保持冻结。缺价保护后的流程图另见 player/（E339-01）。', 'Regular', 16, DIM)
im.crop((0, 0, im.size[0], y + 50)).save(os.path.join(W, 'yr-01-读数改正.png')); print('YR_SHEET_OK', im.size)
