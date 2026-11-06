# ART-UI-11 MAIN366 (Claude): review board - the 派人档 from 受损 on its own MAIN364 run (return and yard preview: originals), 补给 / 雇佣 / 在岗
# (示意 cards, installed texts) and where it joins the staging-main364 frames. 1080 tier; each tile with step, picture source, run and balance.
# Usage: python r6_sheets.py <work dir> <游戏 root>
import sys, os, json
from PIL import Image, ImageDraw, ImageFont
W, ROOT = sys.argv[1:3]
FONTS = os.path.join(ROOT, 'Starship-Interior', 'artifacts', 'freight-art-v132', 'fonts', 'HarmonyOS_Sans_SC', 'HarmonyOS_Sans_SC_%s.ttf')
font = lambda w, px: ImageFont.truetype(FONTS % w, int(px))
BG, INK, SUB, DIM, ACC, AMB, CARD = (14, 18, 22), (232, 238, 236), (170, 186, 186), (110, 126, 130), (94, 211, 197), (255, 181, 71), (11, 16, 19)
def T(d, xy, s, w='Regular', px=18, col=INK): d.text(xy, s, font=font(w, px), fill=col)
D = json.load(open(os.path.join(W, 'data', 'session-states.json'), encoding='utf-8'))
A = [('c-damaged', '缺件'), ('c-haven', '去向框 · 选启明港'), ('c-resumed', '续航启明港'), ('c-inspect', '船坞检测'), ('c-quote', '报价预览 · 不可彻修'), ('c-own', '自备件 · 缺件')]
B = [('t-c-supply', '补给 · 购买 1 件'), ('t-c-supply-fail', '买包未保存 · 重试'), ('t-c-bought', '已买 · 去船员 4'), ('t-c-crew', '船员 · 空缺'), ('t-c-crew-fail', '雇佣未保存 · 重试'),
     ('t-c-crew-s0', '在岗 · 由你接管'), ('t-c-crew-a1', '在岗 · 轮机员负责 · 泵芯已授权')]
C = [('c-equipped', 'F3 · 派轮机员'), ('c-arrived', '到岗 · 授权 / 撤回'), ('c-ledger', '结算 · 船员支出 80')]
TW, TH, GX, GY, COLS, X0 = 440, 248, 12, 96, 4, 40
def rows(n): return (n + COLS - 1) // COLS
H = 112 + 3 * 40 + (rows(len(A)) + rows(len(B)) + rows(len(C))) * (TH + GY) + 60
im = Image.new('RGB', (X0 * 2 + COLS * TW + (COLS - 1) * GX, H), BG); d = ImageDraw.Draw(im)
T(d, (40, 26), 'ART-UI-11 MAIN366（候选 staging-main366）· 派人档上手：返港 → 补给 → 雇佣与职责 → 派工', 'Medium', 26)
T(d, (40, 70), '每格：步骤、画面来源、档与余额。职责与泵芯只管冷链；推进抢修在 F3 派工。', 'Regular', 17, SUB)
def tile(sid, cap, i, y0, k):
    st = D['states'][sid]; mo = D['money'][st['at']]; x = X0 + (i % COLS) * (TW + GX); y = y0 + (i // COLS) * (TH + GY)
    if st.get('kind') == 'text':
        d.rectangle((x, y, x + TW - 1, y + TH - 1), fill=CARD, outline=DIM); T(d, (x + 22, y + 22), st['cardTitle'], 'Medium', 18)
        for j, l in enumerate(st['cardLines']): T(d, (x + 22, y + 56 + 22 * j), l, 'Regular', 14, SUB)
        xx = x + 22
        for a in st.get('cardActions', []):
            w = 18 + 14 * len(a[0]); d.rectangle((xx, y + TH - 40, xx + w, y + TH - 14), outline=(78, 108, 114)); T(d, (xx + 8, y + TH - 37), a[0], 'Regular', 13); xx += w + 8
    else:
        p = os.path.normpath(os.path.join(W, D['img'][st['img']]['1080'])); im.paste(Image.open(p).convert('RGB').resize((TW, TH), Image.LANCZOS), (x, y)); d.rectangle((x - 1, y - 1, x + TW, y + TH), outline=DIM)
    src = st['src']['1080'] if isinstance(st['src'], dict) else st['src']
    T(d, (x, y + TH + 8), '%s%d %s' % (k, i + 1, cap), 'Medium', 15, ACC); T(d, (x, y + TH + 32), src, 'Regular', 13, AMB if src.startswith('派生') else DIM)
    T(d, (x, y + TH + 54), '%s · 余额 %s · %s' % (mo['run'], mo['credits'], mo['kits']), 'Regular', 13, SUB)
y = 120
for title, L, k in (('派人档 · 返港（MAIN364 本档原图）', A, 'A'), ('补给与雇佣（本档未拍：示意，字取现装原文）', B, 'B'), ('接上 staging-main364（按路径引用）', C, 'C')):
    T(d, (40, y), title, 'Medium', 18, INK); y += 34
    for i, (sid, cap) in enumerate(L): tile(sid, cap, i, y, k)
    y += rows(len(L)) * (TH + GY) + 6
T(d, (40, y), '雇佣不收钱；离港预留工资 −80，到港结清 0。写盘失败不生效，原位重试；长按或双击只提交一次。入口 session.html。', 'Regular', 16, DIM)
im.save(os.path.join(W, 'm366-01-派人档上手.png')); print('M366_SHEET_OK', im.size)
