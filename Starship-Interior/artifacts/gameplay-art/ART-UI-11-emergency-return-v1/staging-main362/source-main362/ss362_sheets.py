# ART-UI-11 MAIN362 (Claude): review board - chapter six of the session on the Delivery362 Shipping originals (1080 tier, scaled thumbnails),
# BR-004 到港 → 拒写 → 卸货 / 离架 / 首车入库 / 归位中 → 已归位 → 船坞 → 最近结算 / 结算单 / 历史 → 委托 → 退出重进, plus s8-done and BR-003 hv-settled;
# each tile with its state, the frame it shows and the balance of its money row.
# Usage: python ss362_sheets.py <work dir> <游戏 root>
import sys, os, json
from PIL import Image, ImageDraw, ImageFont
W, ROOT = sys.argv[1:3]
FONTS = os.path.join(ROOT, 'Starship-Interior', 'artifacts', 'freight-art-v132', 'fonts', 'HarmonyOS_Sans_SC', 'HarmonyOS_Sans_SC_%s.ttf')
font = lambda w, px: ImageFont.truetype(FONTS % w, int(px))
BG, INK, SUB, DIM, ACC, AMB = (14, 18, 22), (232, 238, 236), (170, 186, 186), (110, 126, 130), (94, 211, 197), (255, 181, 71)
def T(d, xy, s, w='Regular', px=18, col=INK): d.text(xy, s, font=font(w, px), fill=col)
D = json.load(open(os.path.join(W, 'data', 'session-states.json'), encoding='utf-8'))
STEPS = [('b4-arrive', '到港'), ('b4-save-failed', '拒写 → 重试交付'), ('b4-unloading', '卸货开始 · 待卸 12'), ('b4-unloading-why', '按 C'),
         ('b4-offbay-why', '离架未入库 · 按 C'), ('b4-first', '首车入库 · 待卸 4'), ('b4-returning-why', '全数入库 · 归位中 · 按 C'), ('b4-done', '已归位'),
         ('b4-yard', '靠港 F2 · 船坞（5 = 账本）'), ('b4-ledger', '最近结算'), ('b4-bill', '展开结算单'), ('b4-history', '历史流水'),
         ('b4-contract', '委托 · BR-004 已结算'), ('b4-next-orders', '查看新订单'), ('b4-reopened', '退出重进'), ('b4-reopened-ledger', '重进后账本'),
         ('s8-done', '远望 · 清仓归位'), ('hv-settled', 'BR-003 · 已结算')]
TW, TH, GX, GY = 440, 248, 12, 92; COLS = 4; X0, Y0 = 40, 112
rows = (len(STEPS) + COLS - 1) // COLS; H = Y0 + rows * (TH + GY) + 70
im = Image.new('RGB', (X0 * 2 + COLS * TW + (COLS - 1) * GX, H), BG); d = ImageDraw.Draw(im)
T(d, (40, 26), 'ART-UI-11 MAIN362（候选 staging-main362）· BR-004 第六章：Delivery362 同版 Shipping 原图', 'Medium', 26)
T(d, (40, 70), '1080 原图缩略。每格：序号与状态、画面文件、余额。', 'Regular', 17, SUB)
for i, (sid, cap) in enumerate(STEPS):
    st = D['states'][sid]; rel = D['img'][st['img']]['1080']; m = D['money'][st['at']]
    x = X0 + (i % COLS) * (TW + GX); y = Y0 + (i // COLS) * (TH + GY)
    im.paste(Image.open(os.path.normpath(os.path.join(W, rel))).convert('RGB').resize((TW, TH), Image.LANCZOS), (x, y))
    d.rectangle((x - 1, y - 1, x + TW, y + TH), outline=DIM)
    T(d, (x, y + TH + 8), '%d %s' % (i + 1, cap), 'Medium', 15, ACC)
    name = os.path.basename(rel)[:-len('-1080.png')]
    T(d, (x, y + TH + 32), name + ('（原图去 C 提示框）' if name.startswith('d-') else '（C 原因：规则推导）' if sid == 'b4-first' else ''), 'Regular', 13, DIM)
    T(d, (x, y + TH + 54), '余额 ' + m['credits'], 'Regular', 14, AMB)
T(d, (40, H - 50), '拒写不改钱货；重试只结算一次；重进不再付款。入口 session.html，与 staging-main359 同目录。', 'Regular', 16, DIM)
im.save(os.path.join(W, 'm362-01-BR004原图会话.png')); print('M362_SHEET_OK', im.size)
