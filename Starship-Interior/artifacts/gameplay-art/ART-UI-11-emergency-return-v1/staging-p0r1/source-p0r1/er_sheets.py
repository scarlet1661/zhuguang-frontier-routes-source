# ART-UI-11 · 带伤紧急返港 p0r1 (Claude): one labelled review board - the 去向 list before / after (staging-p0 vs p0r1, 1080p crops)
# and the shipyard branch the p0r1 frame completes. Player frames stay unannotated in player/.
# Usage: python er_sheets.py <游戏 root> <work dir>
import sys, os
from PIL import Image, ImageDraw, ImageFont
ROOT, W = sys.argv[1:3]
K = os.path.dirname(os.path.abspath(W))
FONTS = os.path.join(ROOT, 'Starship-Interior', 'artifacts', 'freight-art-v132', 'fonts', 'HarmonyOS_Sans_SC', 'HarmonyOS_Sans_SC_%s.ttf')
font = lambda w, px: ImageFont.truetype(FONTS % w, int(px))
BG, INK, SUB, DIM, ACC, AMB = (14, 18, 22), (232, 238, 236), (170, 186, 186), (110, 126, 130), (94, 211, 197), (255, 181, 71)
def T(d, xy, s, w='Regular', px=18, col=INK): d.text(xy, s, font=font(w, px), fill=col)
im = Image.new('RGB', (1900, 1380), BG); d = ImageDraw.Draw(im)
T(d, (40, 28), 'ART-UI-11 · p0r1：去向框不再暗示另外两港不安全；启明港线补上交回手动', 'Medium', 32)
T(d, (40, 80), '只换了去向框三帧、补了一帧；其余 10 张关键帧与 staging-p0 逐字节相同，按原路径读取。', 'Regular', 18, SUB)
crop = (680, 330, 1240, 720)   # the 去向 pane at 1080p
for j, (lab, p) in enumerate((('staging-p0', os.path.join(K, 'staging-p0', 'player', 'k2-near-1080.png')), ('p0r1', os.path.join(W, 'player', 'k2-near-1080.png')))):
    x = 40 + j * 920; c = Image.open(p).convert('RGB').crop(crop).resize((840, 585), Image.LANCZOS); im.paste(c, (x, 160))
    T(d, (x, 124), lab, 'Medium', 22, ACC if j else DIM)
T(d, (40, 760), 'staging-p0：远望站行写「最近安全港」，读起来像启明港和石脊矿港不安全，玩家可能因此不敢去船坞港或交付地。', 'Regular', 18, SUB)
T(d, (40, 790), 'p0r1：列表标题「可安全停靠」说明三港都安全；远望站行内只写「最近」。默认仍选中交付地，主动作只有一个。', 'Regular', 18, SUB)
T(d, (40, 850), '启明港线（p0r1 补画第 4 刻）：选有船坞的港 → X 交回手动 → C 重新接管，导航目的地保持启明港', 'Medium', 22, ACC)
for j, (fid, cap) in enumerate((('k2-yard', '选中启明港（有船坞）'), ('k4-manual-yard', '交回手动：大字启明港，交付地一行在'), ('k3-yard', '重新接管：仍去启明港'))):
    x = 40 + j * 610; p = os.path.join(W, 'player', fid + '-1080.png')
    im.paste(Image.open(p).convert('RGB').resize((580, 326), Image.LANCZOS), (x, 896)); T(d, (x, 1230), cap, 'Regular', 18, SUB)
T(d, (40, 1300), '玩家图不带标注，在 player/（p0r1 自有 8 张）与 ../staging-p0/player/（复用 10 张）；本板只供审阅。', 'Regular', 16, DIM)
im.save(os.path.join(W, 'er-p0r1-对照.png')); print('ER_SHEET_OK', im.size)
