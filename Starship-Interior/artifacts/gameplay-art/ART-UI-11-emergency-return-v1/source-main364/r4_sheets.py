# ART-UI-11 MAIN364 (Claude): review board - the 派人档 branch on the MAIN364 originals: 1080 = 玩家接手 (full path), 720 = 轮机员做完 (its own
# frames), and the two endings side by side (自修档 2536 / 派人档 2456, not merged). Each tile: step, picture source, run and balance.
# Usage: python r4_sheets.py <work dir> <游戏 root>
import sys, os, json
from PIL import Image, ImageDraw, ImageFont
W, ROOT = sys.argv[1:3]
FONTS = os.path.join(ROOT, 'Starship-Interior', 'artifacts', 'freight-art-v132', 'fonts', 'HarmonyOS_Sans_SC', 'HarmonyOS_Sans_SC_%s.ttf')
font = lambda w, px: ImageFont.truetype(FONTS % w, int(px))
BG, INK, SUB, DIM, ACC, AMB, CARD = (14, 18, 22), (232, 238, 236), (170, 186, 186), (110, 126, 130), (94, 211, 197), (255, 181, 71), (11, 16, 19)
def T(d, xy, s, w='Regular', px=18, col=INK): d.text(xy, s, font=font(w, px), fill=col)
D = json.load(open(os.path.join(W, 'data', 'session-states.json'), encoding='utf-8'))
A1080 = [('c-equipped', '派轮机员'), ('c-arrived', '授权使用抢修包'), ('c-bypass', '作业中 · 离座接手'), ('c-console', '诊断台 · 接手抢修'), ('c-taken', '接手后 · 接通旁路'),
         ('c-patched', '临修完成 · 柜内 0'), ('c-stopover', '原合同 · 续运'), ('t-crew-depart', '离港 · 预留工资'), ('t-crew-arrive', '石脊 · 交付并卸货'),
         ('t-crew-fail', '交付未保存 · 重试'), ('c-ledger', '账本 · 船员支出 80'), ('c-history', '历史流水')]
B720 = [('c-bypass', '作业中 · 等待'), ('c-patched', '轮机员做完 · 柜内 0'), ('c-ledger', '账本 · 船员支出 80'), ('c-history', '历史流水')]
END = [('l-settled', '自修档结局 · 2536'), ('c-ledger', '派人档结局 · 2456')]
TW, TH, GX, GY, COLS, X0 = 440, 248, 12, 96, 4, 40
def rows(n): return (n + COLS - 1) // COLS
H = 112 + 3 * 40 + (rows(len(A1080)) + rows(len(B720)) + rows(len(END))) * (TH + GY) + 60
im = Image.new('RGB', (X0 * 2 + COLS * TW + (COLS - 1) * GX, H), BG); d = ImageDraw.Draw(im)
T(d, (40, 26), 'ART-UI-11 MAIN364（候选 staging-main364）· 派人档：到岗 / 接手 → 临修 → 续运 → 交付结算', 'Medium', 26)
T(d, (40, 70), '主线沿用 staging-main363。每格：步骤、画面来源、档与余额。两个结局分开记账。', 'Regular', 17, SUB)
def tile(sid, cap, i, y0, k, tier):
    st = D['states'][sid]; mo = D['money'][st['at']]; x = X0 + (i % COLS) * (TW + GX); y = y0 + (i // COLS) * (TH + GY)
    if st.get('kind') == 'text':
        d.rectangle((x, y, x + TW - 1, y + TH - 1), fill=CARD, outline=DIM); T(d, (x + 22, y + 60), st['cardTitle'], 'Medium', 19)
        for j, l in enumerate(st['cardLines']): T(d, (x + 22, y + 100 + 28 * j), l, 'Regular', 15, SUB)
        for j, a in enumerate(st.get('cardActions', [])): d.rectangle((x + 22, y + TH - 56, x + 40 + 16 * len(a[0]), y + TH - 24), outline=(78, 108, 114)); T(d, (x + 30, y + TH - 52), a[0], 'Regular', 15)
    else:
        p = os.path.normpath(os.path.join(W, D['img'][st['img']][tier])); im.paste(Image.open(p).convert('RGB').resize((TW, TH), Image.LANCZOS), (x, y)); d.rectangle((x - 1, y - 1, x + TW, y + TH), outline=DIM)
    src = st['src'][tier] if isinstance(st['src'], dict) else st['src']
    T(d, (x, y + TH + 8), '%s%d %s' % (k, i + 1, cap), 'Medium', 15, ACC); T(d, (x, y + TH + 32), src, 'Regular', 13, AMB if src.startswith('派生') else DIM)
    T(d, (x, y + TH + 54), '%s · 余额 %s · %s' % (mo['run'], mo['credits'], mo['kits']), 'Regular', 13, SUB)
y = 120
for title, L, k, tier in (('派人档 · 1080 玩家接手（全程）', A1080, 'A', '1080'), ('派人档 · 720 轮机员做完（本档原图）', B720, 'B', '720'), ('两个结局（不合并）', END, 'C', '1080')):
    T(d, (40, y), title, 'Medium', 18, INK); y += 34
    for i, (sid, cap) in enumerate(L): tile(sid, cap, i, y, k, tier)
    y += rows(len(L)) * (TH + GY) + 6
T(d, (40, y), '离港预留工资 −80 计一次船员支出；到岗结清不再扣钱。交付拒写不改钱货，重试只结算一次。入口 session.html。', 'Regular', 16, DIM)
im.save(os.path.join(W, 'm364-01-派人档到结算.png')); print('M364_SHEET_OK', im.size)
