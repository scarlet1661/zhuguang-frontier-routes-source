# ART-UI-11 MAIN344 (Claude): one labelled review board - 石脊交付收尾, 带伤直接交付 (accepted frames, gray) against 经启明临修后交付 (new),
# with the per-route reconciliation. Usage: python dl_sheets.py <ART-UI-11 dir> <work dir> <游戏 root>
import sys, os
from PIL import Image, ImageDraw, ImageFont
K, W, ROOT = sys.argv[1:4]
FONTS = os.path.join(ROOT, 'Starship-Interior', 'artifacts', 'freight-art-v132', 'fonts', 'HarmonyOS_Sans_SC', 'HarmonyOS_Sans_SC_%s.ttf')
font = lambda w, px: ImageFont.truetype(FONTS % w, int(px))
BG, INK, SUB, DIM, ACC, AMB = (14, 18, 22), (232, 238, 236), (170, 186, 186), (110, 126, 130), (94, 211, 197), (255, 181, 71)
def T(d, xy, s, w='Regular', px=18, col=INK): d.text(xy, s, font=font(w, px), fill=col)
R339 = os.path.join(K, 'staging-main339r1', 'player'); PL = os.path.join(W, 'player')
TW, TH = 576, 324
im = Image.new('RGB', (1860, 2000), BG); d = ImageDraw.Draw(im)
T(d, (40, 28), 'ART-UI-11 MAIN344 · 石脊交付收尾：带伤直接交付 vs 经启明临修后交付（1080p）', 'Medium', 30)
T(d, (40, 78), '同一笔Ⅲ级食品委托 BR-001，两条路径各用自己的实测档，不合并记账。左列为已验收实拍（Emergency339），右侧为新画面（DriveWork342，结算未实测处留空）。', 'Regular', 18, SUB)
T(d, (40 + 0 * (TW + 26), 120), '带伤直接交付（已交，staging-main339r1）', 'Medium', 20, DIM)
T(d, (40 + 1 * (TW + 26), 120), '经启明临修后交付（新）', 'Medium', 20, ACC)
ROWS = [('卸货中', [(os.path.join(R339, 'rs-unload-start-1080.png'), '结算 +1617 CR · 卸货中', True), (os.path.join(PL, 'dl-unload-start-1080.png'), '结算 +____ CR · 卸货中（未实测）', False)]),
        ('卸完', [(os.path.join(R339, 'rs-unload-done-1080.png'), '交付完成 · +1617 CR', True), (os.path.join(PL, 'dl-unload-done-1080.png'), '交付完成 · +____ CR（未实测）', False)]),
        ('账本（退出重进后）', [(os.path.join(R339, 'rs-reload-ledger-1080.png'), '委托净收 1617 · 维修支出 0 · 余额 1617', True),
                        (os.path.join(PL, 'dl-ledger-1080.png'), '维修支出 91（实测）· 其余留空', False),
                        (os.path.join(PL, 'dl-ledger-history-1080.png'), '历史流水：购包 -91 CR · 临修 +0 CR（新增行）', False)])]
y = 158
for title, row in ROWS:
    T(d, (40, y), title, 'Medium', 22, ACC); y += 36
    for j, (p, cap, eq) in enumerate(row):
        x = 40 + j * (TW + 26); im.paste(Image.open(p).convert('RGB').resize((TW, TH), Image.LANCZOS), (x, y))
        if eq: d.rectangle((x, y, x + TW - 1, y + TH - 1), outline=DIM, width=2)
        T(d, (x, y + TH + 8), cap, 'Regular', 16, DIM if eq else SUB)
    y += TH + 50
T(d, (40, y), '对账', 'Medium', 22, ACC); y += 36
for l in ['带伤直接交付（Emergency339 实测）：起始 0 → 合同净收入 +1617（回执 1687 / −70）→ 最终 1617 CR；无购包、无安装；右推进 67%，上限 170 m/s。',
          '经启明临修后交付（DriveWork342 实测到续运）：起始 1010 → 购包 −91（启明港）→ 安装 0 CR（柜内件）→ 919 CR；合同净收入与最终余额未实测，留空。',
          '结算公式只取合同条款、冷链品质、泵芯与风险津贴，不含抢修包和航线；临修路径的合同净收入按规则同为 1617，待实测。',
          '落坪：两条路径都是 F1「交付并卸货」，画面相同（同一控件见 ART-UI-07 k04-berthed，另一航次），不另画。']:
    T(d, (40, y), l, 'Regular', 17, SUB); y += 30
y += 10; T(d, (40, y), '玩家图不带标注：player/。入口 delivery-sample.html；字段映射与缺口见 delivery-fields.md。', 'Regular', 16, DIM)
im.crop((0, 0, im.size[0], y + 40)).save(os.path.join(W, 'm344-01-石脊交付收尾.png')); print('M344_SHEET_OK')
