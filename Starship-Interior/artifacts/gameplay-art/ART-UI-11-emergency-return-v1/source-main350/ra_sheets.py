# ART-UI-11 MAIN350 / MAIN351 (Claude): review board - departure (reused) and the three 远望站 frames, 1080p row and 720p row.
# Usage: python ra_sheets.py <work dir> <游戏 root> <ART-UI-11 dir>
import sys, os
from PIL import Image, ImageDraw, ImageFont
W, ROOT, K = sys.argv[1:4]
FONTS = os.path.join(ROOT, 'Starship-Interior', 'artifacts', 'freight-art-v132', 'fonts', 'HarmonyOS_Sans_SC', 'HarmonyOS_Sans_SC_%s.ttf')
font = lambda w, px: ImageFont.truetype(FONTS % w, int(px))
BG, INK, SUB, DIM, ACC, AMB = (14, 18, 22), (232, 238, 236), (170, 186, 186), (110, 126, 130), (94, 211, 197), (255, 181, 71)
def T(d, xy, s, w='Regular', px=18, col=INK): d.text(xy, s, font=font(w, px), fill=col)
SRC = {'ps-sold': os.path.join(K, 'staging-main349r1', 'player', 'ps-sold-%s.png'), **{k: os.path.join(W, 'player', k + '-%s.png') for k in ('rv-arrive', 'rv-quote', 'rv-sold')}}
im = Image.new('RGB', (1900, 1200), BG); d = ImageDraw.Draw(im)
T(d, (40, 28), 'ART-UI-11 MAIN351 · 启明先卖 1 U，再带余下 3 U 直达远望站：到港报价 → 卖出或取消持有', 'Medium', 28)
T(d, (40, 76), '实测（MAIN350 / 351）：启明卖 1 U 后余额 3609，余下 3 U 成本 606。出发时预估远望约 264、麦穗约 352；远望第 7 周期报价 = 实收 264（−342），确认后余额 3873；取消则 3 U / 606 / 3609。', 'Regular', 17, SUB)
y = 116; BW, BH = 440, 248
COLS = [('ps-sold', '启明 离港前（复用 staging-main349r1）', '远望约 264 · 麦穗约 352'), ('rv-arrive', '远望站 到港 / 取消报价后', '本港报价 264 · 成本 606（表末）· 余额 3609'),
        ('rv-quote', '远望站 卖出 3 U', '应收 264 · 本批成本 606 · 亏损 −342'), ('rv-sold', '远望站 成交', '实收 264 · 持货 0 U · 余额 3873')]
for j, (f, cap, sub) in enumerate(COLS):
    x = 40 + j * (BW + 20); im.paste(Image.open(SRC[f] % '1080').convert('RGB').resize((BW, BH), Image.LANCZOS), (x, y))
    T(d, (x, y + BH + 8), cap, 'Medium', 15, INK); T(d, (x, y + BH + 30), sub, 'Regular', 14, AMB if f != 'ps-sold' else SUB)
y += BH + 64; T(d, (40, y), '720p', 'Medium', 20, ACC); y += 32
for j, (f, _, _) in enumerate(COLS):
    x = 40 + j * (BW + 20); im.paste(Image.open(SRC[f] % '720').convert('RGB').resize((BW, BH), Image.LANCZOS), (x, y)); d.rectangle((x, y, x + BW - 1, y + BH - 1), outline=DIM, width=1)
y += BH + 24
for l in ['远望站三帧：MAIN350 驾驶舱实拍为底，左栏换成远望站 6 项（无船坞、委托加工），中栏下方舷窗外标牌取自远望站驾驶舱实拍并校正面板色差，右栏按现装规则绘制。',
          '到港页与取消后是同一状态：比较港口按持有 3 U 报价，远望站一行是本港报价（无「约」），启明、麦穗的预估待测留空。预估与同档实收的区别只写在说明里，玩家图不并列。']:
    T(d, (40, y), l, 'Regular', 16, SUB); y += 28
y += 10; T(d, (40, y), '玩家图不带标注：player/。入口 relay-sample.html；E350-01 复验、数据出处与开发日志见 relay-fields.md。', 'Regular', 16, DIM)
im.crop((0, 0, im.size[0], y + 40)).save(os.path.join(W, 'm350-01-带余货去异港.png')); print('M350_SHEET_OK')
