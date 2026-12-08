# ART-UI-11 MAIN360 (Claude): review board - BR-004 到启明港 → 交付（保存失败 → 重试）→ 8 + 4 U 卸货（离架 / 入库 / 归位）→ 船坞 → 账本, the
# session's chapter six as text cards on the CPU-measured Delivery360 values, each with its money row.
# Usage: python ss360_sheets.py <work dir> <游戏 root>
import sys, os, json
from PIL import Image, ImageDraw, ImageFont
W, ROOT = sys.argv[1:3]
FONTS = os.path.join(ROOT, 'Starship-Interior', 'artifacts', 'freight-art-v132', 'fonts', 'HarmonyOS_Sans_SC', 'HarmonyOS_Sans_SC_%s.ttf')
font = lambda w, px: ImageFont.truetype(FONTS % w, int(px))
BG, INK, SUB, DIM, ACC, AMB, CARD = (14, 18, 22), (232, 238, 236), (170, 186, 186), (110, 126, 130), (94, 211, 197), (255, 181, 71), (11, 16, 19)
def T(d, xy, s, w='Regular', px=18, col=INK): d.text(xy, s, font=font(w, px), fill=col)
D = json.load(open(os.path.join(W, 'data', 'session-states.json'), encoding='utf-8'))
im = Image.new('RGB', (1900, 1900), BG); d = ImageDraw.Draw(im)
def cardbox(st, x, y, w, h):
    d.rectangle((x, y, x + w - 1, y + h - 1), fill=CARD, outline=DIM, width=1); T(d, (x + 22, y + 46), st['cardTitle'], 'Medium', 19, INK)
    for i, l in enumerate(st['cardLines']): T(d, (x + 22, y + 84 + 26 * i), l, 'Regular', 14 if len(l) < 34 else 12, SUB)
    for i, a in enumerate(st.get('cardActions', [])):
        d.rectangle((x + 22 + 132 * i, y + h - 50, x + 142 + 132 * i, y + h - 20), outline=(78, 108, 114)); T(d, (x + 32 + 132 * i, y + h - 46), a[0], 'Regular', 15, INK)
T(d, (40, 26), 'ART-UI-11 MAIN360（候选 staging-main360）· BR-004 边境补给 12 U：到港 → 交付 → 8 + 4 U 卸货 → 归位 → 账本', 'Medium', 27)
T(d, (40, 72), '会话第六章。Shipping 原图待补，画面用文字卡；文字与金额取自 Delivery360 的 CPU 实测（不是 GPU 实拍）。下面每格附侧栏金额行。', 'Regular', 17, SUB)
STEPS = [('b4-arrive', '到港'), ('b4-save-failed', '写盘失败一次：交付保存失败'), ('b4-unloading', '交付成功 · 卸货开始'), ('b4-offbay', '货位 1 离架，未入库'),
         ('b4-first', '首车 8 U 入库'), ('b4-returning', '全数入库 · 搬运车归位中'), ('b4-done', '已归位'), ('b4-yard', '靠港 F2：船坞（带伤默认）'),
         ('b4-ledger', '账本 5 · 最近结算'), ('b4-history', '历史流水')]
CW, CH = 445, 230; y = 116
for i, (sid, cap) in enumerate(STEPS):
    st = D['states'][sid]; m = D['money'][st['at']]; x = 40 + (i % 4) * (CW + 13); yy = y + (i // 4) * (CH + 104)
    cardbox(st, x, yy, CW, CH); T(d, (x, yy + CH + 6), '%d %s' % (i + 1, cap), 'Medium', 15, ACC)
    T(d, (x, yy + CH + 30), '余额 ' + m['credits'], 'Regular', 14, AMB); T(d, (x, yy + CH + 52), m['cargo'], 'Regular', 13, SUB)
    T(d, (x, yy + CH + 72), m['deal'][:34], 'Regular', 13, DIM)
y += 3 * (CH + 104) + 10
for i, l in enumerate(['实测（Delivery360，NullRHI 原生 Runtime / Slate）：交付写盘失败不改货物、余额、账本；重试只结算一次，实收 1130 CR，余额 4943 → 6073。',
                       '8 + 4 U 两车：离架后待卸仍 12 U；首车入库才变 4 U；全数入库后仍须等搬运车归位才能启航，归位不新增账目。带伤普通 F2 仍先进船坞，再点账本。',
                       '待补：两档 Shipping 原图（到港、保存失败、卸货各阶段、已归位、船坞、账本、流水）与跨进程重进；到后按 SHA 替换文字卡。入口 session.html，须与 staging-main359 同目录。']):
    T(d, (40, y + i * 28), l, 'Regular', 16, DIM if i != 1 else AMB)
y += 3 * 28 + 20
assert y <= im.size[1], y
im.crop((0, 0, im.size[0], y)).save(os.path.join(W, 'm360-01-BR004交付到账本.png')); print('M360_SHEET_OK', y)
