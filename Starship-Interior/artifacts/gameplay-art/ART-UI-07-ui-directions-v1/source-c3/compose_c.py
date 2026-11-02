# ART-UI-07 (Claude): review images for direction C, third version, from the shots of shots_c.js (source-c3).
#   c3-01-委托缺舱的两条路.png   the order 4 U short: sell the parts or refit the hold, then take it and start loading
#   c3-02-卖出数量与买入.png     sell quantity with the lot cost split, buying water / medicine, food not captured, trade closed while loading
#   c3-03-升级与船员.png        refit receipt and lock, a cold order, the engineer's hire and authorisation, the idle hold
#   c3-04-冷却泵故障.png        flight alert, diagnose -> isolate -> spare -> replace -> retest, bypass, the engineer at work
#   c3-05-操作逻辑.png          the logic sheet
#   c3-06-720p检查.png          real 720p pixels at 1:1, including long place names
# Usage: python compose_c.py <ART-UI-07 work dir>
import sys, os
from PIL import Image, ImageDraw, ImageFont
WORK = sys.argv[1]; S = os.path.join(WORK, 'c3', 'shots'); OUT = os.path.join(WORK, 'c3')
F = {s: ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', s) for s in (22, 24, 34)}; FB = ImageFont.truetype('C:/Windows/Fonts/msyhbd.ttc', 26)
BG, T1, T2, AM = (9, 12, 14), (236, 240, 238), (170, 184, 186), (255, 181, 71)


def grid(name, title, cells, cols=3, cw=864, ch=486):
    lab, gap, top = 50, 14, 74; rows = (len(cells) + cols - 1) // cols
    im = Image.new('RGB', (cols * cw + (cols + 1) * gap, top + rows * (lab + ch + gap) + gap), BG); d = ImageDraw.Draw(im)
    d.text((gap, 18), title, font=F[34], fill=T1)
    for i, (shot, head, note) in enumerate(cells):
        x = gap + (i % cols) * (cw + gap); y = top + (i // cols) * (lab + ch + gap)
        d.text((x + 2, y + 10), head, font=FB, fill=AM); d.text((x + 14 + d.textlength(head, font=FB), y + 12), note, font=F[22], fill=T2)
        im.paste(Image.open(s(shot)).convert('RGB').resize((cw, ch), Image.LANCZOS), (x, y + lab))
    im.save(os.path.join(OUT, name)); print('C3', name, im.size)


s = lambda n, r='1080': os.path.join(S, r, n + '.png')
grid('c3-01-委托缺舱的两条路.png', '委托缺舱：卖配件或扩容，二选一；接单后装货开始，F3 页签挂上进度环', [
    ('order-browse', '1 委托', '工程物资 20 U，还缺 4 U；接单变灰，旁边给两条路'), ('trade-quote', '2a 卖配件', '点“卖配件”直接打开 4 U 报价：应收 274，亏 52'),
    ('order-ready', '3a 再看委托', '卖后余额 2662，接单后余舱 0 U，接单亮起'),
    ('upgrade-browse', '2b 扩容', '24 → 28 U，900 CR；下方货位条标出新增的 3 号货位'), ('order-upgraded', '3b 再看委托', '不卖配件也能接：余额 1488，货舱 8 / 28 U'),
    ('order-taken', '4 已接单', '回执留在动作区；主动作换成“看装货 F3”，F3 页签挂进度环'),
])
grid('c3-02-卖出数量与买入.png', '交易：←→ 改数量，成本按件分摊；买入看余额和余舱；装卸中动作原位变灰', [
    ('trade-qty', '卖 2 U', '应收 139，成本 163，亏 24；异港按 2 U 未取样，写“—”'), ('trade-qty1', '卖 1 U', '应收 70，成本 81（MAIN293 同数），剩 245 CR 留给 3 U'),
    ('trade-water', '买净水 4 U', '应付 158，交易后余额与余舱'), ('trade-medicine', '买药品 4 U', '应付 756；一句冷链提示：超过 8 °C 品质下降'),
    ('trade-food', '食品', '价格未取样：应付写“—”，确认买入不可点'), ('trade-busy', '装卸中', '按灰按钮才出原因：装卸进行中，请等待搬运完成'),
])
grid('c3-03-升级与船员.png', '升级、冷链委托与船员：同一骨架，右下动作区做决定', [
    ('upgrade-done', '已安装', '回执留在动作区，等级 1 / 2，余额 1488'), ('upgrade-locked', '委托中', '接单后不能改装：请先完成当前委托'),
    ('order-cold', '冷链委托', '整批冷链 12 U：一句风险，全损最多扣报酬的 75%'),
    ('crew-browse', '雇佣', '轮机员 · 冷链维修，每航程 80 CR，离港时预留'), ('crew-parts', '材料授权', '泵芯每次 ≤ 120 CR；维修可在轮机员与你之间切换'),
    ('work-idle', '无装卸', '没有委托货时作业台只看货舱：配件和矿料各 4 U'),
])
grid('c3-04-冷却泵故障.png', '航行中的冷却泵故障：告警 → F3 → 诊断 → 隔离 → 换泵芯 → 复测；旁路换成圆形限速符号', [
    ('fly-fault', '航行台', '读数板上方一块告警，F3 页签挂珊瑚色三角'), ('repair-fault', '1 诊断', '步骤条四格，当前一格琥珀实心'),
    ('repair-isolate', '2 隔离或旁路', '主动作隔离；旁路免费但限速 100，暂缓继续升温'),
    ('repair-spare', '3 先领泵芯', '没领泵芯时“换泵芯”带斜纹，按了说“需先领泵芯”'), ('repair-retest', '4 复测', '泵芯已更换，回工程终端复测'),
    ('repair-done', '已修复', '冷却已恢复 · 开始降温；页签和告警同时消失'),
    ('repair-bypass', '旁路中', '推进上限 100 m/s 写进详情；仍可继续隔离换泵'), ('fly-bypass', '航行台', '旁路时告警换成琥珀色限速圆'),
    ('repair-crew', '轮机员检修', '已授权时轮机员自己换泵；可随时由你接管'),
])
Image.open(s('map')).save(os.path.join(OUT, 'c3-05-操作逻辑.png')); print('C3 c3-05')
CROPS = [(s('order-browse', '720'), (840, 40, 1280, 700), '720p 委托缺舱'), (s('repair-isolate', '720'), (840, 40, 1280, 700), '720p 隔离或旁路'),
         (s('trade-qty', '720'), (840, 40, 1280, 700), '720p 卖 2 U'), (s('order-ready', '720-long'), (840, 40, 1280, 700), '720p 长地名：→ 青禾地表港'),
         (s('fly-fault', '720'), (300, 430, 1000, 720), '720p 航行告警'), (s('dock-helm', '720-long'), (300, 520, 1100, 720), '720p 长地名：石脊矿港')]
W = 20 + 4 * (440 + 20); im = Image.new('RGB', (W, 760 + 362), BG); d = ImageDraw.Draw(im); d.text((20, 14), '720p 原始像素（1:1，未放大）', font=F[34], fill=T1)
for i, (p, box, cap) in enumerate(CROPS):
    c = Image.open(p).convert('RGB').crop(box)
    if i < 4:
        x = 20 + i * 460; d.text((x, 72), cap, font=F[24], fill=AM); im.paste(c, (x, 104))
    else:
        x = 20 + (i - 4) * 740; d.text((x, 780), cap, font=F[24], fill=AM); im.paste(c, (x, 812))
im.save(os.path.join(OUT, 'c3-06-720p检查.png')); print('C3 c3-06', im.size)
