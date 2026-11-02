# ART-UI-07 (Claude): one image per key moment - the game as it is now next to directions A, B and C on the same frame (2 x 2, 1280 x 720
# per cell, one line per cell saying what changed). Current frames: MAIN288 / MAIN275 captures, the MAIN293 Slate trade capture laid over
# the same hangar background, and the ledger page as rebuilt from source (first-run-review.png, marked as not a capture).
# Usage: python compare_frames.py <游戏 root> <ART-UI-07 work dir> <ART-UI-05 work dir>
import sys, os
from PIL import Image, ImageDraw, ImageFilter, ImageEnhance, ImageFont
ROOT, WORK, W05 = sys.argv[1:4]
EV = os.path.join(ROOT, 'Starship-Unreal-Lab', 'Automation', 'Evidence')
F = {s: ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', s) for s in (24, 26, 34)}; FB = ImageFont.truetype('C:/Windows/Fonts/msyhbd.ttc', 28)
SH = os.path.join(WORK, 'shots', '1080'); BG = os.path.join(WORK, 'sample', 'bg'); OUT = os.path.join(WORK, 'compare'); os.makedirs(OUT, exist_ok=True)


def cur_trade():
    bg = ImageEnhance.Brightness(Image.open(os.path.join(BG, 'dock-external.jpg')).convert('RGB')).enhance(.62)
    ui = Image.open(os.path.join(EV, 'Trade293-20261101', '194837-518680', 'trade-1080.png')).convert('RGBA')
    a = ui.split()[3]
    if a.getextrema()[0] == 255:                      # captured on an opaque black backdrop: keep only what is not pure black
        a = ui.convert('L').point(lambda v: 255 if v > 6 else 0).filter(ImageFilter.MaxFilter(3))
    bg.paste(ui.convert('RGB'), (0, 0), a); return bg


def cur_ledger():
    bg = ImageEnhance.Brightness(Image.open(os.path.join(BG, 'dock-external.jpg')).convert('RGB')).enhance(.5)
    panel = Image.open(os.path.join(W05, 'first-run-review.png')).convert('RGB').crop((26, 138, 630, 932))   # the ledger panel only, no board notes
    k = 960 / panel.height; panel = panel.resize((round(panel.width * k), 960), Image.LANCZOS); bg.paste(panel, (1920 - panel.width - 32, 32))
    d = ImageDraw.Draw(bg); d.text((40, 1020), '按源码复原的账本页（ART-UI-05 第一版左栏），不是实机截图', font=F[26], fill=(255, 196, 92)); return bg


def shot(p, key):
    return Image.open(os.path.join(SH, '%s-%s.png' % (p, key))).convert('RGB')


MOMENTS = [
    ('01-进港-驾驶座', '进港 · 驾驶座：自动驶入远望站，41 m/s，距港 258 m', Image.open(os.path.join(EV, 'ShippingAcceptance', '20261101-175722-flight274-1080-586d9c05', 'flight-29-04-on.png')).convert('RGB'), 'arrive-cockpit',
     ['现装：左上目标、顶部通知、右侧整块船务面板、左下按键条；仪表上又写一遍进港、远望站、导航接管。',
      'A：窗外不留字；仪表只给 41 m/s、远望站、距港 258 m 和一个"自动"灯。',
      'B：窗外只在站上贴"远望站"和"258 m"；仪表只给航速和"自动"。',
      'C：窗外只有左上工作台页签；仪表上四个固定栏：目标、航速、距港、导航。']),
    ('02-进港-船外', '进港 · 切到船外：同一时刻，仪表看不到了', Image.open(os.path.join(EV, 'ShippingAcceptance', '20261031-222706-flight275-1080-c552ab8b', 'flight275-36-13.png')).convert('RGB'), 'arrive-external',
     ['现装：左上目标、顶部通知、右侧船务面板、底部一串读数和按键条，同时在屏。',
      'A：同一组读数变成底部一条仪表条；站上只有括框。',
      'B：站上方贴"远望站 258 m"，船下贴"41 m/s 自动"，其余不显示。',
      'C：底部一行四栏：目标、航速、距港、导航。']),
    ('03-卖货-报价', '卖货 · 启明港卖出 4 U 工程配件：报价并展开异港', cur_trade(), 'sell-compare',
     ['现装（MAIN293 实际控件）：每种货都列买卖价、库存、行情和差价；报价与"卖到哪里"是连写的几行字。',
      'A：在驾驶台终端里，应收 274 CR、亏损 −52 CR 紧挨"确认卖出 4 U"；异港两行按列对齐。',
      'B：贴在船上的货舱卡，报价就在选中行下；异港估价是旁边另一张卡。',
      'C：靠港台三栏：货品表、报价栏逐行对齐，港口比较是一张表。']),
    ('04-查账', '查账 · 首趟工业运输：赚了多少，现金为什么少 246 CR', cur_ledger(), 'ledger-cash',
     ['现装：经营明细按两次结算切开，看不到 BR-001；现金 +1058 与分项差 80 CR 加工费，没有说明。',
      'A：终端账本，+2908 一个大数，下面委托、配件、现金三行；点"差额 246 CR"解释船上矿料。',
      'B：一张结果卡 +2908；点"少了 246 CR？"展开同一句解释。',
      'C：账单表加右侧对账栏：已实现 2908 − 船上矿料 246 = 现金 2662。']),
]
CW, CH, GAP, LAB, TOP = 1280, 720, 16, 64, 76
NAMES = ['现装', 'A 船载仪表', 'B 目标随行', 'C 三工作台']
for fname, title, cur, key, notes in MOMENTS:
    W, H = 2 * CW + 3 * GAP, TOP + 2 * (LAB + CH) + 3 * GAP
    im = Image.new('RGB', (W, H), (10, 13, 15)); d = ImageDraw.Draw(im); d.text((GAP, 18), title, font=F[34], fill=(236, 240, 238))
    for i, (frame, name, note) in enumerate(zip([cur] + [shot(p, key) for p in 'ABC'], NAMES, notes)):
        x = GAP + (i % 2) * (CW + GAP); y = TOP + (i // 2) * (LAB + CH + GAP)
        d.rectangle([x, y, x + CW, y + LAB - 6], fill=(30, 38, 42) if i == 0 else (18, 40, 44))
        d.text((x + 14, y + 13), name, font=FB, fill=(255, 196, 92) if i == 0 else (111, 224, 210))
        d.text((x + 14 + d.textlength(name, font=FB) + 22, y + 15), note.split('：', 1)[1], font=F[24], fill=(220, 228, 226))
        im.paste(frame.resize((CW, CH), Image.LANCZOS), (x, y + LAB))
    im.save(os.path.join(OUT, fname + '.png')); print('COMPARE', fname, im.size)
