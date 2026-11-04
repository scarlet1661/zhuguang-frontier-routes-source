# ART-UI-11 · 带伤紧急返港 (Claude): one labelled review board for the three checks (player frames stay unannotated in player/).
# Usage: python er_sheets.py <游戏 root> <work dir>
import sys, os, json
from PIL import Image, ImageDraw, ImageFont
ROOT, W = sys.argv[1:3]
FONTS = os.path.join(ROOT, 'Starship-Interior', 'artifacts', 'freight-art-v132', 'fonts', 'HarmonyOS_Sans_SC', 'HarmonyOS_Sans_SC_%s.ttf')
P0R2 = os.path.join(ROOT, 'Starship-Interior', 'artifacts', 'gameplay-art', 'ART-UI-04-first-interception-v1', 'staging-p0r2', 'frames', '1080')
font = lambda w, px: ImageFont.truetype(FONTS % w, int(px))
BG, INK, SUB, DIM, ACC, AMB = (14, 18, 22), (232, 238, 236), (170, 186, 186), (110, 126, 130), (94, 211, 197), (255, 181, 71)
TW, TH, GX, GY = 576, 324, 26, 96
def T(d, xy, s, w='Regular', px=18, col=INK): d.text(xy, s, font=font(w, px), fill=col)
ROWS = [('① 截击结束后按 C：先问去向，选没有船坞的最近安全港', [('e4', '已脱离截击艇（现装，ART-UI-04 p0r2 e4 原图）', '按 C'), ('k2-near', '去向：选中最近安全港远望站（无船坞）', '导航前往远望站 C'),
                                                        ('k3-near', '导航去远望站；航行台另写「交付地 石脊矿港」', 'X 交回手动')]),
        ('② 途中交回手动，再让导航接管：去向保留', [('k4-manual', '手动；C 接管，目的地仍是远望站', '导航接管 C'), ('k3-near', '重新接管：同第 3 刻，仍去远望站，不再问去向', '（抵达）'),
                                         ('k2-yard', '另一选择：有船坞的启明港（报价见 ART-UI-10 船坞报价）', '导航前往启明港 C')]),
        ('③ 在近港停靠后，委托和货物仍在，继续前往交付地', [('k6-docked', '停靠远望站：目的地石脊矿港，货舱 8 / 24 U', '启航 C'), ('k7-contract', '继续前往石脊矿港：只写一个目的地', '—'),
                                                ('k2-contract', '去向框打开时的默认：交付地，再按 C 沿原航线继续', '继续前往石脊矿港 C')])]
im = Image.new('RGB', (40 + 3 * TW + 2 * GX + 40, 150 + 3 * (TH + GY + 54)), BG); d = ImageDraw.Draw(im)
T(d, (40, 28), 'ART-UI-11 · 带伤紧急返港：去向、交回手动、停靠后继续委托（1080p 关键帧）', 'Medium', 34)
T(d, (40, 82), '实测起点：右推进 66.66%（显示 67%），左推进 100%，上限 170 m/s。委托：青禾至石脊食品直运，青禾地表港 → 石脊矿港，8 U，Ⅲ。截击点放在无人区中途（设计例）；距离、航时留空。', 'Regular', 18, SUB)
y = 140
for title, items in ROWS:
    T(d, (40, y), title, 'Medium', 24, ACC); y += 40
    for j, (fid, cap, act) in enumerate(items):
        x = 40 + j * (TW + GX)
        p = os.path.join(P0R2, 'e4-clear.png') if fid == 'e4' else os.path.join(W, 'player', fid + '-1080.png')
        im.paste(Image.open(p).convert('RGB').resize((TW, TH), Image.LANCZOS), (x, y))
        T(d, (x, y + TH + 8), cap, 'Regular', 17, SUB); T(d, (x, y + TH + 32), '主动作：' + act, 'Regular', 16, AMB if act not in ('—', '（抵达）') else DIM)
    y += TH + GY
T(d, (40, y - 20), '玩家图不带标注，在 player/；本板只供审阅。可点样板 emergency-sample.html，字段与按钮映射 er-fields.md。', 'Regular', 16, DIM)
im.crop((0, 0, im.size[0], y + 20)).save(os.path.join(W, 'er-01-三段操作.png')); print('ER_SHEET_OK', im.size)
