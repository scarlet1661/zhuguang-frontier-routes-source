# ART-UI-05 (Claude, MAIN291): the target sample of the first processing order on the trade page - one order "4 U ore + 80 CR -> 4 U
# parts" through quote, accepted, progress at an outer port, ready at Qiming and collected, plus the two save failures (confirm, collect).
# Each column keeps only what the player needs at that moment, built from installed controls only: the top status line (balance), the
# market row hold count, the processing block lines / button / feedback line, the bottom message and the ledger row. Small grey tags
# name the installed control of every element. PIL only, no game files written.
# Usage: python pt_sample.py <out png>
import sys
from PIL import Image, ImageDraw, ImageFont
OUT = sys.argv[1]
FONT = 'C:/Windows/Fonts/msyh.ttc'; F = {s: ImageFont.truetype(FONT, s) for s in (15, 16, 18, 20, 21, 24, 26, 30)}
BG, PANEL, EDGE, TXT, DIM, TEAL, AMBER, ERR = (12, 15, 18), (19, 31, 38), (54, 74, 82), (226, 233, 231), (112, 126, 131), (96, 214, 200), (255, 196, 92), (240, 120, 100)
BTN, BTN_EDGE, TAG = (28, 44, 52), (82, 110, 118), (128, 142, 148)
COLS = [
    {'name': '1 报价', 'at': '启明港', 'bal': ('余额 1240 CR', TXT), 'hold': [('矿料', '4 U', TXT)],
     'block': [('委托加工', 26, TXT, '标题行'), ('自带矿料 4 U → 工程配件 4 U', 21, TXT, '说明行'), ('加工费 80 CR · 付款后 1160 CR', 21, TXT, '报价行'),
               ('含原料成本 192 CR · 48.00 CR/U', 20, TXT, '成本行'), ('工期：两段航程 · 启明港领取', 20, TXT, '工期行')],
     'btn': ('确认加工', True), 'msg': None, 'ledger': None, 'know': '付多少、换什么、何时何地领'},
    {'name': '2 已受理', 'at': '启明港', 'bal': ('余额 1160 CR', AMBER), 'hold': [('矿料', '0 U', AMBER)],
     'block': [('委托加工', 26, TXT, '标题行'), ('加工中 · 还需完成 2 段航程', 21, TXT, '状态行')],
     'btn': ('领取成品', False), 'msg': ('加工已受理：4 U 矿料 → 4 U 工程配件，80 CR；两段航程后回启明港领取。', TXT), 'ledger': ('委托加工 · 矿料 → 工程配件', '−80 CR'),
     'know': '矿和 80 CR 已交出；还差两程'},
    {'name': '3 外港查看进度', 'at': '远望站（顺路跑货，第 1 次抵达）', 'bal': None, 'hold': [('工程配件', '0 U', DIM)],
     'block': [('委托加工', 26, TXT, '标题行'), ('加工中 · 还需完成 1 段航程', 21, TXT, '状态行'), ('请回启明港领取。', 20, TXT, '原因行')],
     'btn': ('领取成品', False), 'msg': None, 'ledger': None, 'know': '还差一程；这里领不了'},
    {'name': '4 回启明可领', 'at': '启明港（第 2 次抵达）', 'bal': None, 'hold': [('工程配件', '0 U', DIM)],
     'block': [('委托加工', 26, TXT, '标题行'), ('工程配件 4 U · 已完工', 21, TXT, '状态行')],
     'btn': ('领取成品', True), 'msg': None, 'ledger': None, 'know': '完工了，点一下装船', 'note': '货位不足时原因行：需要空出 4 U 货位，成品继续保存在厂内。'},
    {'name': '5 已领件', 'at': '启明港', 'bal': None, 'hold': [('工程配件', '4 U', AMBER)],
     'block': [('委托加工', 26, TXT, '标题行'), ('已领取 · 工程配件 4 U 已装船', 21, TEAL, '反馈行·建议')],
     'btn': ('查看加工价格', True), 'msg': ('已领取 4 U 工程配件。', TXT), 'ledger': ('领取工程配件 4 U', '+0 CR'), 'know': '4 U 配件在货舱里'},
    {'name': '失败 · 确认时', 'at': '启明港 · 写盘失败', 'bal': ('余额 1240 CR（未扣）', ERR), 'hold': [('矿料', '4 U（未交出）', ERR)],
     'block': [('委托加工', 26, TXT, '标题行'), ('自带矿料 4 U → 工程配件 4 U', 21, TXT, '说明行'), ('保存失败，本次操作未生效。', 21, ERR, '反馈行')],
     'btn': ('查看加工价格', True), 'msg': ('保存失败，本次操作未生效。', ERR), 'ledger': ('（无新流水）', ''), 'know': '没受理；重新看价再确认'},
    {'name': '失败 · 领件时', 'at': '启明港 · 写盘失败', 'bal': None, 'hold': [('工程配件', '0 U（未装船）', ERR)],
     'block': [('委托加工', 26, TXT, '标题行'), ('工程配件 4 U · 已完工', 21, TXT, '状态行'), ('保存失败，本次操作未生效。', 21, ERR, '反馈行')],
     'btn': ('领取成品', True), 'msg': ('保存失败，本次操作未生效。', ERR), 'ledger': ('（无新流水）', ''), 'know': '成品还在厂里；可再点领取'},
]
CW, GAP, X0, Y0 = 400, 20, 28, 140
W = X0 * 2 + len(COLS) * CW + (len(COLS) - 1) * GAP; H = 960
im = Image.new('RGB', (W, H), BG); d = ImageDraw.Draw(im)
d.text((X0, 16), '首次委托加工 · 贸易页样板：一笔「4 U 矿料 + 80 CR → 4 U 工程配件」从报价到领件，以及两种保存失败', font=F[30], fill=TXT)
d.text((X0, 60), '每栏只留玩家当下要知道的信息；元素全是现装控件（灰色小字为控件名；"建议"= 复用现有反馈行的新文案）。琥珀 = 与上一状态相比变化的数；红 = 失败与"未发生"。余额、持货、底部提示、流水都按现装规则变化。', font=F[20], fill=DIM)
d.text((X0, 90), '失败栏：余额不扣、矿料不交出、配件不装船、流水不新增，块内与底部提示只有失败文字；报价作废需重新看价，领件失败保留"已完工"可再领。其他数字为示例。', font=F[20], fill=ERR)


def wrap(text, font, width):
    out, line = [], ''
    for ch in text:
        if d.textlength(line + ch, font=font) > width:
            out.append(line); line = ''
        line += ch
    return out + [line]


for i, c in enumerate(COLS):
    x = X0 + i * (CW + GAP); y = Y0
    d.text((x, y), c['name'], font=F[26], fill=ERR if c['name'].startswith('失败') else TEAL); d.text((x, y + 34), c['at'], font=F[16], fill=DIM)
    y += 64
    d.rounded_rectangle([x, y, x + CW, y + 44], radius=5, fill=PANEL, outline=EDGE)
    d.text((x + 10, y + 4), '顶部状态', font=F[15], fill=TAG)
    if c['bal']:
        d.text((x + 10, y + 20), c['bal'][0], font=F[18], fill=c['bal'][1])
    else:
        d.text((x + 10, y + 20), '（本栏不涉及余额）', font=F[16], fill=DIM)
    y += 54
    d.rounded_rectangle([x, y, x + CW, y + 470], radius=6, fill=PANEL, outline=EDGE, width=2); py = y
    for j, t in enumerate(['航行', '委托', '贸易', '升级', '账本']):
        cx = x + CW / 5 * j + CW / 10; d.text((cx, py + 8), t, font=F[16], fill=TXT if t == '贸易' else DIM, anchor='mt')
        if t == '贸易':
            d.line([(cx - 20, py + 31), (cx + 20, py + 31)], fill=TEAL, width=3)
    yy = py + 44
    for g, v, col in c['hold']:
        d.text((x + 12, yy), g, font=F[20], fill=TXT); d.text((x + 120, yy + 2), '持货 ' + v, font=F[18], fill=col); d.text((x + CW - 10, yy + 4), '货品行', font=F[15], fill=TAG, anchor='ra'); yy += 30
    d.line([(x + 8, yy + 4), (x + CW - 8, yy + 4)], fill=EDGE); yy += 16
    for text, size, col, tag in c['block']:
        for ln in wrap(text, F[size], CW - 84):
            d.text((x + 12, yy), ln, font=F[size], fill=col); yy += size + 8
        d.text((x + CW - 10, yy - size - 4), tag, font=F[15], fill=TAG, anchor='ra'); yy += 6
    on = c['btn'][1]; d.rounded_rectangle([x + 12, yy + 4, x + CW - 12, yy + 44], radius=5, fill=BTN, outline=TEAL if on else BTN_EDGE, width=2 if on else 1)
    d.text((x + CW / 2, yy + 24), c['btn'][0], font=F[21], fill=TXT if on else DIM, anchor='mm'); d.text((x + CW - 14, yy + 50), '按钮' + ('' if on else '（不可点）'), font=F[15], fill=TAG, anchor='ra'); yy += 76
    if c.get('note'):
        for ln in wrap(c['note'], F[16], CW - 24):
            d.text((x + 12, yy), ln, font=F[16], fill=DIM); yy += 22
    ty = py + 482
    if c['msg']:
        lines = wrap(c['msg'][0], F[18], CW - 20); hgt = 30 + 24 * len(lines)
        d.rounded_rectangle([x, ty, x + CW, ty + hgt], radius=6, fill=(24, 36, 42), outline=EDGE); d.text((x + 10, ty + 5), '底部提示', font=F[15], fill=TAG)
        for k, ln in enumerate(lines):
            d.text((x + 10, ty + 26 + 24 * k), ln, font=F[18], fill=c['msg'][1])
        ty += hgt + 10
    if c['ledger']:
        d.text((x, ty), '账本 · 历史流水', font=F[15], fill=TAG); d.text((x, ty + 20), c['ledger'][0], font=F[18], fill=TXT if c['ledger'][1] else ERR)
        if c['ledger'][1]:
            d.text((x + CW, ty + 20), c['ledger'][1], font=F[18], fill=AMBER, anchor='ra')
    d.text((x, H - 66), '玩家此刻要知道：', font=F[16], fill=DIM)
    for k, ln in enumerate(wrap(c['know'], F[20], CW)):
        d.text((x, H - 44 + 24 * k), ln, font=F[20], fill=ERR if c['name'].startswith('失败') else TEAL)
im.save(OUT)
print('PT_SAMPLE', OUT, im.size)
