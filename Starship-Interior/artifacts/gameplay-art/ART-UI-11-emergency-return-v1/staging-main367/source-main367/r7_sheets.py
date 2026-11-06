# ART-UI-11 MAIN367 (Claude): review board - N367-01 on the crew page (hire not saved stays 空缺, a 解约 not saved stays 在岗), the 派工 / 撤回 /
# 授权 failures at both layers (unchanged frame + the contract copy in the sample box) and their single successful retry. 1080 tier.
# Usage: python r7_sheets.py <work dir> <游戏 root>
import sys, os, json
from PIL import Image, ImageDraw, ImageFont
W, ROOT = sys.argv[1:3]
FONTS = os.path.join(ROOT, 'Starship-Interior', 'artifacts', 'freight-art-v132', 'fonts', 'HarmonyOS_Sans_SC', 'HarmonyOS_Sans_SC_%s.ttf')
font = lambda w, px: ImageFont.truetype(FONTS % w, int(px))
BG, INK, SUB, DIM, ACC, AMB, CARD = (14, 18, 22), (232, 238, 236), (170, 186, 186), (110, 126, 130), (94, 211, 197), (255, 181, 71), (11, 16, 19)
def T(d, xy, s, w='Regular', px=18, col=INK): d.text(xy, s, font=font(w, px), fill=col)
D = json.load(open(os.path.join(W, 'data', 'session-states.json'), encoding='utf-8'))
A = [('t-c-crew', '空缺 · 雇佣轮机员'), ('t-c-crew-fc', '雇佣未保存（写盘）· 仍空缺'), ('t-c-crew-s0', '重试成功 · 在岗'), ('t-c-crew-s0-fk', '解约未保存（检查点）· 仍在岗')]
B = [('c-equipped-fk', '派工未保存（检查点）· 无请求'), ('c-equipped-fc', '派工未保存（写盘）· 无请求'), ('c-arrived-cancel-fc', '撤回未保存 · 请求仍在'), ('c-arrived-auth-fk', '授权未保存 · 不预留')]
C = [('c-equipped', '派工（原按钮）'), ('c-arrived', '请求成立 · 一次'), ('c-bypass', '授权成功 · 已预留一件'), ('c-bypass-wfail', '后台完成未保存 · 重试保存')]
TW, TH, GX, GY, COLS, X0 = 440, 248, 12, 96, 4, 40
def rows(n): return (n + COLS - 1) // COLS
H = 112 + 3 * 40 + (rows(len(A)) + rows(len(B)) + rows(len(C))) * (TH + GY) + 60
im = Image.new('RGB', (X0 * 2 + COLS * TW + (COLS - 1) * GX, H), BG); d = ImageDraw.Draw(im)
T(d, (40, 26), 'ART-UI-11 MAIN367（候选 staging-main367）· 招聘标记小修 + 派工 / 撤回 / 授权拒写恢复', 'Medium', 26)
T(d, (40, 70), '每格：步骤、画面来源、档与余额。失败提示按契约源码推导，落点待补拍；画面为失败前同一状态。', 'Regular', 17, SUB)
def tile(sid, cap, i, y0, k):
    st = D['states'][sid]; mo = D['money'][st['at']]; x = X0 + (i % COLS) * (TW + GX); y = y0 + (i // COLS) * (TH + GY)
    if st.get('kind') == 'text':
        d.rectangle((x, y, x + TW - 1, y + TH - 1), fill=CARD, outline=DIM); T(d, (x + 22, y + 18), st['cardTitle'], 'Medium', 18)
        for j, l in enumerate(st['cardLines']): T(d, (x + 22, y + 50 + 21 * j), l, 'Regular', 14, AMB if l.startswith('保存失败') else SUB)
        xx = x + 22
        for a in st.get('cardActions', []):
            w = 18 + 14 * len(a[0]); d.rectangle((xx, y + TH - 40, xx + w, y + TH - 14), outline=(78, 108, 114)); T(d, (xx + 8, y + TH - 37), a[0], 'Regular', 13); xx += w + 8
    else:
        p = os.path.normpath(os.path.join(W, D['img'][st['img']]['1080'])); im.paste(Image.open(p).convert('RGB').resize((TW, TH), Image.LANCZOS), (x, y)); d.rectangle((x - 1, y - 1, x + TW, y + TH), outline=DIM)
        if st.get('notice'):
            f = font('Regular', 15); w = int(f.getlength(st['notice'])) + 28; bx = x + (TW - w) // 2; by = y + TH - 64
            d.rectangle((bx, by, bx + w, by + 30), fill=(16, 26, 30), outline=(78, 108, 114)); d.text((bx + 14, by + 5), st['notice'], font=f, fill=INK)
    src = st['src']['1080'] if isinstance(st['src'], dict) else st['src']
    T(d, (x, y + TH + 8), '%s%d %s' % (k, i + 1, cap), 'Medium', 15, ACC); T(d, (x, y + TH + 32), src[:30] + ('…' if len(src) > 30 else ''), 'Regular', 13, AMB if src.startswith('示意（失败') else DIM)
    T(d, (x, y + TH + 54), '%s · 余额 %s · %s' % (mo['run'], mo['credits'], mo['kits']), 'Regular', 13, SUB)
y = 120
for title, L, k in (('船员页 · N367-01（雇佣 → 解约 → 未保存 → 重进 → 重试）', A, 'A'), ('派工 / 撤回 / 授权 · 两层失败（检查点 / 指令写盘）', B, 'B'),
                    ('原按钮重试只生效一次；只有后台完成失败用「重试保存」', C, 'C')):
    T(d, (40, y), title, 'Medium', 18, INK); y += 34
    for i, (sid, cap) in enumerate(L): tile(sid, cap, i, y, k)
    y += rows(len(L)) * (TH + GY) + 6
T(d, (40, y), '失败不改钱货、不建请求或工单；切页、重进不生效。不用「重试维修 / 重试保存」代替原按钮。入口 session.html。', 'Regular', 16, DIM)
im.save(os.path.join(W, 'm367-01-派工拒写恢复.png')); print('M367_SHEET_OK', im.size)
