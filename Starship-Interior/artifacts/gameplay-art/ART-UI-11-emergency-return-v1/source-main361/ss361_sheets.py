# ART-UI-11 MAIN361 (Claude): review board - BR-004 到启明港 → 拒写 → 原位重试 → 8 + 4 U 卸货（离架 / 入库 / 最后归位）→ 船坞 → 最近结算 / 结算单 /
# 历史流水 → 退出重进, the session's chapter six as text cards on the Delivery360 CPU values; each card with its C reason, money row and the
# Delivery361 capture stem that will replace it.
# Usage: python ss361_sheets.py <work dir> <游戏 root>
import sys, os, json
from PIL import Image, ImageDraw, ImageFont
W, ROOT = sys.argv[1:3]
FONTS = os.path.join(ROOT, 'Starship-Interior', 'artifacts', 'freight-art-v132', 'fonts', 'HarmonyOS_Sans_SC', 'HarmonyOS_Sans_SC_%s.ttf')
font = lambda w, px: ImageFont.truetype(FONTS % w, int(px))
BG, INK, SUB, DIM, ACC, AMB, CARD = (14, 18, 22), (232, 238, 236), (170, 186, 186), (110, 126, 130), (94, 211, 197), (255, 181, 71), (11, 16, 19)
def T(d, xy, s, w='Regular', px=18, col=INK): d.text(xy, s, font=font(w, px), fill=col)
D = json.load(open(os.path.join(W, 'data', 'session-states.json'), encoding='utf-8')); CAP = D['pendingCaptures']['byState']
im = Image.new('RGB', (1900, 2200), BG); d = ImageDraw.Draw(im)
def cardbox(st, x, y, w, h):
    d.rectangle((x, y, x + w - 1, y + h - 1), fill=CARD, outline=DIM, width=1); T(d, (x + 22, y + 40), st['cardTitle'], 'Medium', 19, INK)
    for i, l in enumerate(st['cardLines']): T(d, (x + 22, y + 78 + 26 * i), l, 'Regular', 14 if len(l) < 34 else 12, SUB)
    for i, a in enumerate(st.get('cardActions', [])):
        wa = 18 + 15 * len(a[0]); x0 = x + 22 + sum(26 + 15 * len(b[0]) for b in st['cardActions'][:i])
        d.rectangle((x0, y + h - 50, x0 + wa, y + h - 20), outline=(78, 108, 114)); T(d, (x0 + 9, y + h - 46), a[0], 'Regular', 15, INK)
    why = (st.get('refuse') or {}).get('act:depart')
    if why: tw = 30 + 15 * len(why); d.rectangle((x + w - tw - 20, y + h - 96, x + w - 20, y + h - 64), fill=(16, 26, 30), outline=(78, 108, 114)); T(d, (x + w - tw - 5, y + h - 91), why, 'Regular', 15, INK)
T(d, (40, 26), 'ART-UI-11 MAIN361（候选 staging-main361）· BR-004：交付拒写 → 原位重试 → 8 + 4 U 卸货 → 最后归位 → 船坞 → 账本 / 结算单 → 重进', 'Medium', 26)
T(d, (40, 72), '会话第六章，文字卡；文字与金额取自 Delivery360 CPU 实测。按 C 的原因按 DepartureCause 在卡上短暂显示（右下框）。每格下方：余额、货物、待替换原图名。', 'Regular', 17, SUB)
STEPS = [('b4-arrive', '到港'), ('b4-save-failed', '写盘失败一次 → 拒写'), ('b4-unloading', '重试成功 · 卸货开始'), ('b4-offbay', '离架，未入库'),
         ('b4-first', '首车 8 U 入库'), ('b4-returning', '全数入库 · 最后归位中'), ('b4-done', '已归位（F2 = 靠港按钮）'), ('b4-yard', '靠港 F2：船坞（带伤默认）'),
         ('b4-ledger', '账本 5 · 最近结算'), ('b4-bill', '展开BR-004 结算单'), ('b4-history', '展开历史流水'), ('b4-reopened', '退出重进（结算后）')]
CW, CH = 445, 240; y = 116
for i, (sid, cap) in enumerate(STEPS):
    st = D['states'][sid]; m = D['money'][st['at']]; x = 40 + (i % 4) * (CW + 13); yy = y + (i // 4) * (CH + 104)
    cardbox(st, x, yy, CW, CH); T(d, (x, yy + CH + 6), '%d %s' % (i + 1, cap), 'Medium', 15, ACC)
    T(d, (x, yy + CH + 30), '余额 ' + m['credits'], 'Regular', 14, AMB); T(d, (x, yy + CH + 52), m['cargo'], 'Regular', 13, SUB)
    T(d, (x, yy + CH + 72), '待替换：' + (CAP.get(sid) or '无计划机位（已报工程补拍）' if sid == 'b4-bill' else CAP.get(sid) or '（重进页无计划机位）'), 'Regular', 13, DIM)
y += 3 * (CH + 104) + 10
for i, l in enumerate(['N361-01：已归位卡按 F2 与「靠港 F2」按钮同一入口，长按只进一次。N361-02：卸货开始 / 离架 / 首车入库 / 最后归位按 C 只显示当前原因，不启航、不重复结算。',
                       '拒写不改钱货（余额 4943）；重试只结算一次（实收 1130，余额 6073）。保存失败后重进回到到港；结算后重进账本不变、不再付款。',
                       '结算单展开：报酬 1200 CR、服务费 −70 CR（最近结算时不列实收行）。原图到齐后按 pending-captures.json 的路径和 SHA 替换；入口 session.html，须与 staging-main359 同目录。']):
    T(d, (40, y + i * 28), l, 'Regular', 16, DIM if i != 1 else AMB)
y += 3 * 28 + 20
assert y <= im.size[1], y
im.crop((0, 0, im.size[0], y)).save(os.path.join(W, 'm361-01-BR004交付到重进.png')); print('M361_SHEET_OK', y)
