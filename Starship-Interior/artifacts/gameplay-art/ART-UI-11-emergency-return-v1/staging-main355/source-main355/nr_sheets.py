# ART-UI-11 MAIN354 r2 / MAIN355 (Claude): review board - 合作社收成回运 at 启明港 (arrive, unload, back home, settlement) and the return-path fixes.
# Usage: python nr_sheets.py <work dir> <游戏 root> <ART-UI-11 dir>
import sys, os
from PIL import Image, ImageDraw, ImageFont
W, ROOT, K = sys.argv[1:4]
FONTS = os.path.join(ROOT, 'Starship-Interior', 'artifacts', 'freight-art-v132', 'fonts', 'HarmonyOS_Sans_SC', 'HarmonyOS_Sans_SC_%s.ttf')
font = lambda w, px: ImageFont.truetype(FONTS % w, int(px))
BG, INK, SUB, DIM, ACC, AMB = (14, 18, 22), (232, 238, 236), (170, 186, 186), (110, 126, 130), (94, 211, 197), (255, 181, 71)
def T(d, xy, s, w='Regular', px=18, col=INK): d.text(xy, s, font=font(w, px), fill=col)
P = lambda k, t: os.path.join(W, 'player', '%s-%s.png' % (k, t))
im = Image.new('RGB', (1900, 2600), BG); d = ImageDraw.Draw(im)
def paste(path, x, y, w, h):
    im.paste(Image.open(path).convert('RGB').resize((w, h), Image.LANCZOS), (x, y)); d.rectangle((x, y, x + w - 1, y + h - 1), outline=DIM, width=1)
T(d, (40, 26), 'ART-UI-11 MAIN355（候选 staging-main355）· 合作社收成回运 → 启明港 → 卸货 → 归位 → 结算', 'Medium', 28)
T(d, (40, 72), '沿用现装工作台。8 U、货位 8 / 0 / 0 按 MAIN355 原生结果；实收和结算后余额留空，等同档验证。353 / 354 / 354r1 保持冻结，已验画面按路径引用。', 'Regular', 17, SUB)
y = 116; T(d, (40, y), '① 短流程 haven-settle.html：到港 → 交付并卸货 → 卸货中 → 已归位 → 结算（账本）→ 下一步经营', 'Medium', 18, ACC); y += 32
BW, BH = 900, 506
G = [('hv-arrive', '到港：货舱 8 / 24 U，主按钮「交付并卸货」'), ('hv-unloading', '卸货中：结算 +____ CR；还要卸 8 U · 1 个货位；两键都在等'),
     ('hv-unloaded', '已归位：交付完成 +____ CR；已入库 8 U；查看新订单为主键'), ('hv-ledger', '结算：最近结算，实收 / 余额等留空，在船成本 0 CR，展开BR-003 结算单')]
for i, (k, cap) in enumerate(G):
    x = 40 + (i % 2) * (BW + 20); yy = y + (i // 2) * (BH + 44); paste(P(k, '1080'), x, yy, BW, BH); T(d, (x, yy + BH + 8), cap, 'Regular', 15, SUB)
y += 2 * (BH + 44) + 8
T(d, (40, y), '② 返回路径核对：在冻结的 354r1 上复现，14 项中 4 项不符，本包修正（样板逻辑，游戏没改）', 'Medium', 18, ACC); y += 32
for l, c in [('双击「接取委托」第二下落到「一键装货」、双击「一键装货」第二下落到「启航」→ 双击的第二下不再触发', AMB),
             ('忙时按启航 / C：原因多带规则、只进侧栏、连按叠加 → 画面下方只显示当前原因（现装 bench toast），2.6 秒或原因变化即消失', AMB),
             ('其余 10 项本来就对：接单后回委托仍是已接单；按住回车只接一次、只装一次；启航后无输入再触发；切分辨率保留状态', SUB)]:
    T(d, (56, y), '· ' + l, 'Regular', 15, c); y += 27
y += 8; TW, TH = 445, 250
for j, (k, cap) in enumerate((('nx-loading-why', 'nx-loading-why：还要装 __ U。'), ('hv-unloading-why', 'hv-unloading-why：还要卸 8 U。'))):
    x = 40 + j * (TW + 13); paste(P(k, '1080'), x, y, TW, TH); T(d, (x, y + TH + 6), cap, 'Regular', 14, SUB)
x3 = 40 + 2 * (TW + 13) + 10
for i, l in enumerate(['提示框按现装代码：通知框同一底图，内边距 12，Style(20)，', '离底 146 居中，底色约 86% 不透明（在「航道」标牌上实测）；', '文字 = DepartureCause()，不加说明。',
                       '麦穗装货那张沿用冻结底图，读数留空，原图到后一并回填。']):
    T(d, (x3, y + 20 + i * 28), l, 'Regular', 15, SUB)
y += TH + 40; T(d, (40, y), '720p（通知按原生位置折行）', 'Medium', 18, ACC); y += 32
for j, k in enumerate(('hv-arrive', 'hv-unloading', 'hv-unloaded', 'hv-ledger')):
    x = 40 + j * (TW + 13); paste(P(k, '720'), x, y, TW, TH); T(d, (x, y + TH + 6), k + '-720', 'Regular', 14, DIM)
y += TH + 40
for l in ['做法：同一艘船 11-04 启明港原生到港 / 卸货 / 账本图；面板区各图逐像素一致（差 ≤0.12），清除处取同港「在途委托」页原像素；归位后货位 1 实线框取自石脊「已归位」原生图。',
          '收货区 8 U 下的 8 根竖条按货舱图代码画（每 U 一根）；货位行的对勾在 HarmonyOS 缺字形，游戏里不显示（同 11-03 实拍）。',
          '「最近结算」从 BR-002 之后算起，会含配件两笔卖出：按测试档售货损益应为 −402，图上留空，请同档核对。按 F2 先停哪一页（船上有未彻修损伤时可能是船坞）待实拍。']:
    T(d, (40, y), l, 'Regular', 15, SUB); y += 28
y += 6; T(d, (40, y), '入口 haven-settle.html（短流程）、next-order.html（麦穗接单起的整条链，含返回路径修正）；数据出处与开发日志见 haven-fields.md。', 'Regular', 16, DIM)
im.crop((0, 0, im.size[0], y + 40)).save(os.path.join(W, 'm355-01-启明港卸货结算.png')); print('M355_SHEET_OK')
