# ART-UI-11 MAIN373 (Claude): review board - the Session373 originals on the historical 派人档 chain at 石脊 (落坪 → 到港 → 交付写盘失败 → 卸货 →
# 卸完 → BR-001 结算单 → 结算单 + 历史 → 结算后首屏), with the 919 验收档 Session372 frames shown apart, and what is still 示意. Each tile: step,
# source label, 档 and balance at that tier. No new picture.
# Usage: python r13_sheets.py <work dir> <游戏 root>
import sys, os, json
from PIL import Image, ImageDraw, ImageFont
W, ROOT = sys.argv[1:3]
FONTS = os.path.join(ROOT, 'Starship-Interior', 'artifacts', 'freight-art-v132', 'fonts', 'HarmonyOS_Sans_SC', 'HarmonyOS_Sans_SC_%s.ttf')
font = lambda w, px: ImageFont.truetype(FONTS % w, int(px))
BG, INK, SUB, DIM, ACC, AMB, CARD = (14, 18, 22), (232, 238, 236), (170, 186, 186), (110, 126, 130), (94, 211, 197), (255, 181, 71), (11, 16, 19)
def T(d, xy, s, w='Regular', px=18, col=INK): d.text(xy, s, font=font(w, px), fill=col)
D = json.load(open(os.path.join(W, 'data', 'session-states.json'), encoding='utf-8'))
ROWS_ = [('Session373 · 派人档历史链 石脊：落坪 → 到港 → 交付写盘失败 → 重试一次后卸货（839 → 2456）', 'A',
          [('t-crew-landed', '石脊落坪 · 外视', '1080'), ('t-crew-arrive', '到港 · 交付并卸货', '1080'), ('t-crew-fail', '交付写盘失败 · 货钱不变', '1080'), ('t-crew-unload', '重试一次 · 卸货中', '1080')]),
         ('Session373 · 卸货步骤与结算（账本页沿用已验 364 原图）', 'B',
          [('t-crew-returning', '已入库 · 搬运车归位中', '1080'), ('t-crew-ready', '卸货完成 · 启航解锁', '1080'), ('c-receipt', 'BR-001 结算单', '1080'), ('r-settled-first', '结算后重进 · 外视首屏', '1080')]),
         ('分档对照与仍缺', 'C', [('c-taken-wfail', '919 验收档 · 玩家完工拒写（372）', '1080'), ('c-ledger', '派人档账本（364）', '1080'), ('t-crew-depart', '离港预留工资 · 示意', '1080')])]
TW, TH, GX, GY, COLS, X0 = 440, 248, 12, 96, 4, 40
H = 112 + len(ROWS_) * (40 + TH + GY) + 60
im = Image.new('RGB', (X0 * 2 + COLS * TW + (COLS - 1) * GX, H), BG); d = ImageDraw.Draw(im)
T(d, (40, 26), 'ART-UI-11 MAIN373（候选 staging-main373）· Session372 / 373 原图一次收口', 'Medium', 26)
T(d, (40, 70), '每格：步骤、画面来源、该档位的档与余额。石脊段只用派人档历史链原图（839 → 2456），不与 919 验收档、2536 自修档混用。', 'Regular', 17, SUB)
def tile(sid, cap, t, i, y, k):
    st = D['states'][sid]; at = st['at'][t] if isinstance(st['at'], dict) else st['at']; mo = D['money'][at]; x = X0 + i * (TW + GX)
    if st.get('kind') == 'text':
        d.rectangle((x, y, x + TW - 1, y + TH - 1), fill=CARD, outline=DIM); T(d, (x + 22, y + 18), st['cardTitle'], 'Medium', 18)
        for j, l in enumerate(st['cardLines']): T(d, (x + 22, y + 50 + 21 * j), l, 'Regular', 14, SUB)
        xx = x + 22
        for a in st.get('cardActions', []):
            w = 18 + 14 * len(a[0]); d.rectangle((xx, y + TH - 40, xx + w, y + TH - 14), outline=(78, 108, 114)); T(d, (xx + 8, y + TH - 37), a[0], 'Regular', 13); xx += w + 8
    else:
        p = os.path.normpath(os.path.join(W, D['img'][st['img']][t])); im.paste(Image.open(p).convert('RGB').resize((TW, TH), Image.LANCZOS), (x, y)); d.rectangle((x - 1, y - 1, x + TW, y + TH), outline=DIM)
    src = st['src'][t] if isinstance(st['src'], dict) else st['src']
    T(d, (x, y + TH + 8), '%s%d %s' % (k, i + 1, cap), 'Medium', 15, ACC); T(d, (x, y + TH + 32), src[:31] + ('…' if len(src) > 31 else ''), 'Regular', 13, AMB if src.startswith('示意') else DIM)
    T(d, (x, y + TH + 54), '%s · %s · 余额 %s · %s' % (t, mo['run'].replace('（Crew368 独立合成）', ''), mo['credits'], mo['kits']), 'Regular', 13, SUB)
y = 120
for title, k, L in ROWS_:
    T(d, (40, y), title, 'Medium', 18, INK); y += 34
    for i, (sid, cap, t) in enumerate(L): tile(sid, cap, t, i, y, k)
    y += TH + GY + 6
T(d, (40, y), '验收档 = Crew368 独立合成（919 CR），派人档 = Drive364 整趟（839 → 2456），只在同一数值处切换。完整映射见 frame-map.md；入口 session.html。', 'Regular', 16, DIM)
im.save(os.path.join(W, 'm373-01-石脊结算收口.png')); print('M373_SHEET_OK', im.size)
