# ART-UI-11 MAIN369 (Claude): review board - N369-01 (Crew368 originals now in place of the 示意 boxes), the native stages added (前往诊断台,
# 已撤回, 正在隔离, new-process first screens), the continuous run's later half on the 364 frames, and what is still 示意 (boxes drawn where the
# game shows them). 1080 tier; no new picture. Each tile: step, source label, 档 and balance.
# Usage: python r9_sheets.py <work dir> <游戏 root>
import sys, os, json
from PIL import Image, ImageDraw, ImageFont
W, ROOT = sys.argv[1:3]
FONTS = os.path.join(ROOT, 'Starship-Interior', 'artifacts', 'freight-art-v132', 'fonts', 'HarmonyOS_Sans_SC', 'HarmonyOS_Sans_SC_%s.ttf')
font = lambda w, px: ImageFont.truetype(FONTS % w, int(px))
BG, INK, SUB, DIM, ACC, AMB, CARD = (14, 18, 22), (232, 238, 236), (170, 186, 186), (110, 126, 130), (94, 211, 197), (255, 181, 71), (11, 16, 19)
def T(d, xy, s, w='Regular', px=18, col=INK): d.text(xy, s, font=font(w, px), fill=col)
D = json.load(open(os.path.join(W, 'data', 'session-states.json'), encoding='utf-8'))
ROWS_ = [('N369-01 · 示意框换成同状态原图（船员页、雇佣 / 派工 / 授权两层拒写）', 'A',
          [('t-c-crew-s0', '船员页 · 在岗待命'), ('t-c-crew-fk', '雇佣 · 检查点：顶部警示'), ('c-equipped-fc', '派工 · 写盘：顶部通知'), ('c-arrived-auth-fk', '授权 · 检查点：顶部警示')]),
         ('原生阶段与新进程首屏（按状态匹配，不按失败类型）', 'B',
          [('c-going', '派工后 · 前往诊断台'), ('c-going-cancel-fc', '前往时撤回 · 写盘失败'), ('r-send-first', '派工拒写后重进 · 外视首屏'), ('c-isolate', '授权重试一次 · 正在隔离')]),
         ('后半程复用 364 原图（档切换：验收档 → 派人档，同为 919 / 柜内 1）', 'C',
          [('c-arrived', '已到诊断台 · 可授权'), ('c-taken', '1080 接手抢修'), ('c-patched', '临修完成 · 柜内 0'), ('c-ledger', '结算 · 余额 2456')]),
         ('仍为示意（提示框画在游戏显示的位置；缺图单列）', 'D',
          [('t-c-crew-s0-fk', '解约 / 职责 / 泵芯 · 检查点'), ('c-arrived-cancel-fc', '已到岗撤回 · 写盘'), ('c-bypass-wfail', '后台完工失败 · 重试保存'), ('t-crew-arrive', '石脊着陆 · 交付')])]
TW, TH, GX, GY, COLS, X0 = 440, 248, 12, 96, 4, 40
H = 112 + len(ROWS_) * (40 + TH + GY) + 60
im = Image.new('RGB', (X0 * 2 + COLS * TW + (COLS - 1) * GX, H), BG); d = ImageDraw.Draw(im)
T(d, (40, 26), 'ART-UI-11 MAIN369（候选 staging-main369）· N369-01 原图回填 + 招聘到续运结算连续验收会话', 'Medium', 26)
T(d, (40, 70), '每格：步骤、画面来源、档与余额。Crew368 原图按路径与 SHA 引用；示意框只在没有原图的状态上。', 'Regular', 17, SUB)
sc = TW / 1920
def tile(sid, cap, i, y, k):
    st = D['states'][sid]; mo = D['money'][st['at']]; x = X0 + i * (TW + GX)
    if st.get('kind') == 'text':
        d.rectangle((x, y, x + TW - 1, y + TH - 1), fill=CARD, outline=DIM); T(d, (x + 22, y + 18), st['cardTitle'], 'Medium', 18)
        for j, l in enumerate(st['cardLines']): T(d, (x + 22, y + 50 + 21 * j), l, 'Regular', 14, SUB)
        xx = x + 22
        for a in st.get('cardActions', []):
            w = 18 + 14 * len(a[0]); d.rectangle((xx, y + TH - 40, xx + w, y + TH - 14), outline=(78, 108, 114)); T(d, (xx + 8, y + TH - 37), a[0], 'Regular', 13); xx += w + 8
    else:
        p = os.path.normpath(os.path.join(W, D['img'][st['img']]['1080'])); im.paste(Image.open(p).convert('RGB').resize((TW, TH), Image.LANCZOS), (x, y)); d.rectangle((x - 1, y - 1, x + TW, y + TH), outline=DIM)
        if st.get('notice'):
            b = D['noticeBox']['1080'][st['noticeKind']]; bx0, by0, bx1, by1 = [int(round(v * sc)) for v in b]
            d.rectangle((x + bx0, y + by0, x + bx1, y + by1), fill=(23, 36, 42), outline=AMB); T(d, (x + bx0 + 6, y + by0 + 1), st['notice'], 'Regular', 8, INK)
    src = st['src']['1080'] if isinstance(st['src'], dict) else st['src']
    T(d, (x, y + TH + 8), '%s%d %s' % (k, i + 1, cap), 'Medium', 15, ACC); T(d, (x, y + TH + 32), src[:31] + ('…' if len(src) > 31 else ''), 'Regular', 13, AMB if src.startswith('示意') else DIM)
    T(d, (x, y + TH + 54), '%s · 余额 %s · %s' % (mo['run'].replace('（Crew368 独立合成）', ' Crew368'), mo['credits'], mo['kits']), 'Regular', 13, SUB)
y = 120
for title, k, L in ROWS_:
    T(d, (40, y), title, 'Medium', 18, INK); y += 34
    for i, (sid, cap) in enumerate(L): tile(sid, cap, i, y, k)
    y += TH + GY + 6
T(d, (40, y), '示意框为琥珀描边，位置同原图顶部警示 / 通知。完整画面映射见 frame-map.md；入口 session.html。', 'Regular', 16, DIM)
im.save(os.path.join(W, 'm369-01-原图回填与连续会话.png')); print('M369_SHEET_OK', im.size)
