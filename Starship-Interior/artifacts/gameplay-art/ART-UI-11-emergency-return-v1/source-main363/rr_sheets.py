# ART-UI-11 MAIN363 (Claude): review board - the session's main line (自修档 → 结算档, one save) and the 派人档 branch, 1080 tier; each tile with
# its step, where the picture comes from (工程原图 + 档 / 派生 / 示意) and the money row of its run. Text cards are drawn as cards.
# Usage: python rr_sheets.py <work dir> <游戏 root>
import sys, os, json
from PIL import Image, ImageDraw, ImageFont
W, ROOT = sys.argv[1:3]
FONTS = os.path.join(ROOT, 'Starship-Interior', 'artifacts', 'freight-art-v132', 'fonts', 'HarmonyOS_Sans_SC', 'HarmonyOS_Sans_SC_%s.ttf')
font = lambda w, px: ImageFont.truetype(FONTS % w, int(px))
BG, INK, SUB, DIM, ACC, AMB, CARD = (14, 18, 22), (232, 238, 236), (170, 186, 186), (110, 126, 130), (94, 211, 197), (255, 181, 71), (11, 16, 19)
def T(d, xy, s, w='Regular', px=18, col=INK): d.text(xy, s, font=font(w, px), fill=col)
D = json.load(open(os.path.join(W, 'data', 'session-states.json'), encoding='utf-8'))
MAIN = [('p-damaged', '缺件'), ('p-haven', '去向框 · 选启明港'), ('p-quote', '船坞只看报价'), ('p-nokit', '靠港缺件'), ('p-supply', '补给 · 购买 1 件'),
        ('p-retry', '写盘失败 · 原位重试'), ('p-equipped', '柜内 1 件'), ('t-self2', '诊断台 · 接通旁路'), ('p-patched', '临修完成 · 柜内 0'), ('p-stopover', '原合同 · 续运'),
        ('t-arrive', '石脊 · 交付并卸货'), ('l-settled', '账本 · 重进后')]
CREW = [('c-equipped', '派轮机员'), ('c-arrived', '授权使用抢修包'), ('c-bypass', '轮机员作业中'), ('c-console', '诊断台 · 接手抢修'), ('c-taken', '接手后 · 接通旁路'),
        ('c-patched', '临修完成 · 柜内 0'), ('c-stopover', '原合同 · 续运'), ('t-crew-depart', '离港 · 工资预留')]
TW, TH, GX, GY, COLS, X0 = 440, 248, 12, 96, 4, 40
def rows(n): return (n + COLS - 1) // COLS
H = 112 + 40 + rows(len(MAIN)) * (TH + GY) + 50 + rows(len(CREW)) * (TH + GY) + 60
im = Image.new('RGB', (X0 * 2 + COLS * TW + (COLS - 1) * GX, H), BG); d = ImageDraw.Draw(im)
T(d, (40, 26), 'ART-UI-11 MAIN363（候选 staging-main363）· 受损 → 返港补件 → 临修 → 续运 → 交付结算', 'Medium', 26)
T(d, (40, 70), '1080 缩略。每格：步骤、画面来源、档与余额。主线为同一存档；派人档另算，止于离港。', 'Regular', 17, SUB)
def tile(sid, cap, i, y0, k):
    st = D['states'][sid]; mo = D['money'][st['at']]; x = X0 + (i % COLS) * (TW + GX); y = y0 + (i // COLS) * (TH + GY)
    if st.get('kind') == 'text':
        d.rectangle((x, y, x + TW - 1, y + TH - 1), fill=CARD, outline=DIM); T(d, (x + 22, y + 60), st['cardTitle'], 'Medium', 19)
        for j, l in enumerate(st['cardLines']): T(d, (x + 22, y + 100 + 28 * j), l, 'Regular', 15, SUB)
        for j, a in enumerate(st.get('cardActions', [])): d.rectangle((x + 22, y + TH - 56, x + 40 + 16 * len(a[0]), y + TH - 24), outline=(78, 108, 114)); T(d, (x + 30, y + TH - 52), a[0], 'Regular', 15)
    else:
        rel = D['img'][st['img']]['1080']; im.paste(Image.open(os.path.join(W, rel)).convert('RGB').resize((TW, TH), Image.LANCZOS), (x, y)); d.rectangle((x - 1, y - 1, x + TW, y + TH), outline=DIM)
    src = st['src']['1080'] if isinstance(st['src'], dict) else st['src']
    T(d, (x, y + TH + 8), '%s%d %s' % (k, i + 1, cap), 'Medium', 15, ACC); T(d, (x, y + TH + 32), src, 'Regular', 13, AMB if src.startswith('派生') else DIM)
    T(d, (x, y + TH + 54), '%s · 余额 %s · %s' % (mo['run'], mo['credits'], mo['kits']), 'Regular', 13, SUB)
y = 120; T(d, (40, y), '主线（自修档 → 结算档，同一存档）', 'Medium', 18, INK); y += 34
for i, (sid, cap) in enumerate(MAIN): tile(sid, cap, i, y, 'A')
y += rows(len(MAIN)) * (TH + GY) + 6; T(d, (40, y), '派人档（同航次另一次运行，雇佣轮机员；石脊结算未实测）', 'Medium', 18, INK); y += 34
for i, (sid, cap) in enumerate(CREW): tile(sid, cap, i, y, 'B')
y += rows(len(CREW)) * (TH + GY)
T(d, (40, y + 4), '买包拒写不扣钱；重试只扣一次；安装只耗一件；重进不重扣、不重付。入口 session.html。', 'Regular', 16, DIM)
im.save(os.path.join(W, 'm363-01-返港补件到交付.png')); print('M363_SHEET_OK', im.size)
