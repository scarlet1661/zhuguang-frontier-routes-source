# ART-UI-11 MAIN347 (Claude): one labelled review board - the 石脊 next-order captures referenced as they are (MAIN347 run), then the new
# 启明港 frames (卸货结算后 → 委托加工 / 交易). Usage: python qm_sheets.py <work dir> <游戏 root>
import sys, os
from PIL import Image, ImageDraw, ImageFont
W, ROOT = sys.argv[1:3]
FONTS = os.path.join(ROOT, 'Starship-Interior', 'artifacts', 'freight-art-v132', 'fonts', 'HarmonyOS_Sans_SC', 'HarmonyOS_Sans_SC_%s.ttf')
font = lambda w, px: ImageFont.truetype(FONTS % w, int(px))
BG, INK, SUB, DIM, ACC, AMB = (14, 18, 22), (232, 238, 236), (170, 186, 186), (110, 126, 130), (94, 211, 197), (255, 181, 71)
def T(d, xy, s, w='Regular', px=18, col=INK): d.text(xy, s, font=font(w, px), fill=col)
EV = os.path.join(ROOT, 'Starship-Unreal-Lab', 'Automation', 'Evidence', 'ShippingAcceptance', '20261104-140850-playable273-offers1080-46fd35d3')
PL = os.path.join(W, 'player')
im = Image.new('RGB', (1860, 2000), BG); d = ImageDraw.Draw(im)
T(d, (40, 28), 'ART-UI-11 MAIN347 · 石脊续单（实拍引用）→ 矿料运抵启明港 → 下一笔生意（1080p）', 'Medium', 30)
T(d, (40, 78), '石脊：本港 5 单、异地 7 单、接单港为 HarmonyOS，均已在 MAIN347 实拍对齐，直接引用不重出。启明：12 U 委托矿料卸给客户，只有自营矿料能送去加工。', 'Regular', 18, SUB)
y = 120; T(d, (40, y), '石脊续单 · MAIN347 实拍（offers1080 46fd35d3）', 'Medium', 22, ACC); y += 36
TW, TH = 420, 236
for j, (f, cap) in enumerate([('mine-offer', '本港委托 5 单 · 矿料外运 1827'), ('mine-away', '异地机会 7 单 · 接单港'), ('mine-loading', '装货中 · 还要装 12 U'), ('mine-ready', '已归位 · 货位1 8 U + 货位2 4 U · 启航 C')]):
    x = 40 + j * (TW + 26); im.paste(Image.open(os.path.join(EV, f + '.png')).convert('RGB').resize((TW, TH), Image.LANCZOS), (x, y)); d.rectangle((x, y, x + TW - 1, y + TH - 1), outline=DIM, width=2)
    T(d, (x, y + TH + 8), cap, 'Regular', 15, DIM)
y += TH + 52
T(d, (40, y), '启明港 · 卸货结算之后（新画面，金额未实测处留空）', 'Medium', 22, ACC); y += 36
BW, BH = 896, 504
for j, (f, cap, act) in enumerate([('qm-ledger', '账本：BR-002 结算后，委托净收 / 已实现 / 余额留空', '—'), ('qm-factory-none', '委托加工：自营矿料 0 U，委托矿料已交客户', '买入矿料'),
                                   ('qm-trade-buy', '交易 · 矿料：买入 4 U，应付与交易后余额留空', '确认买入 4 U'), ('qm-factory-quote', '委托加工：自营矿料 4 U，加工费 80 CR', '确认加工')]):
    x = 40 + (j % 2) * (BW + 28); yy = y + (j // 2) * (BH + 74)
    im.paste(Image.open(os.path.join(PL, f + '-1080.png')).convert('RGB').resize((BW, BH), Image.LANCZOS), (x, yy))
    T(d, (x, yy + BH + 8), cap, 'Regular', 16, SUB); T(d, (x, yy + BH + 32), '主动作：' + act, 'Regular', 16, AMB if act != '—' else DIM)
y += 2 * (BH + 74) + 6
for l in ['委托矿料是代运货：卸货即交给启明港客户，不进自营货舱；委托加工只收自营矿料（现装 4 U → 工程配件 4 U，80 CR，两段航程，启明港领取）。',
          '提案：加工页中栏只列自营矿料并把委托矿料标为「已交客户」；不能加工时原因直接放在「确认加工」旁，出口「买入矿料」带 4 U 进交易。',
          '实测档自营货舱全空（水 / 食品 / 药品 / 矿料 / 配件 0 U）；结算实收、余额与启明港矿料价未实测，均留空。']:
    T(d, (40, y), l, 'Regular', 17, SUB); y += 30
y += 10; T(d, (40, y), '玩家图不带标注：player/。入口 next-business-sample.html；字段来源与缺口见 next-business-fields.md。', 'Regular', 16, DIM)
im.crop((0, 0, im.size[0], y + 40)).save(os.path.join(W, 'm347-01-启明卸矿与下一笔生意.png')); print('M347_SHEET_OK')
