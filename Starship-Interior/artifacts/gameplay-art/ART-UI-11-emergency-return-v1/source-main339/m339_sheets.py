# ART-UI-11 MAIN339 (Claude): one labelled review board - 远望站临停续运 (the new F2 moment between two reused frames), E339-01 (价格未定时
# 确认置灰), and the shipyard success line on test values. Player frames stay unannotated. Usage: python m339_sheets.py <ART-UI-11 dir> <work dir> <游戏 root>
import sys, os
from PIL import Image, ImageDraw, ImageFont
K, W, ROOT = sys.argv[1:4]
FONTS = os.path.join(ROOT, 'Starship-Interior', 'artifacts', 'freight-art-v132', 'fonts', 'HarmonyOS_Sans_SC', 'HarmonyOS_Sans_SC_%s.ttf')
font = lambda w, px: ImageFont.truetype(FONTS % w, int(px))
BG, INK, SUB, DIM, ACC, AMB = (14, 18, 22), (232, 238, 236), (170, 186, 186), (110, 126, 130), (94, 211, 197), (255, 181, 71)
def T(d, xy, s, w='Regular', px=18, col=INK): d.text(xy, s, font=font(w, px), fill=col)
TW, TH = 576, 324
P0 = os.path.join(K, 'staging-p0', 'player'); PL = os.path.join(W, 'player'); CO = os.path.join(W, 'correction')
ROWS = [('远望站临停：F2 靠港台看到货物仍在船上，一键续运至石脊矿港（只新增中间这一刻）',
         [(P0, 'k6-docked', '引用 staging-p0：停靠远望站，F1 牌「启航 C」', 'F2 打开靠港台'), (PL, 'rw-transit', '新：委托 2 · 在途委托 · 货物仍在船上，未交付', '续运至石脊矿港（Enter）'),
          (P0, 'k7-contract', '引用 staging-p0：离港，导航目的地石脊矿港', '—（导航中）')]),
        ('E339-01：价格未定时「确认彻修」置灰，旁边写原因；点击、Enter、重试都不成交，可换件源或取消',
         [(PL, 'yh-own', '自备件：工时还没有报价', '取消报价 / 改用港供件'), (PL, 'yh-port', '港供件：港供件和工时还没有报价', '取消报价 / 改用自备件'),
          (CO, 'yr-cancel', '取消报价：回到机组详情（读数已改为右推进）', '查看报价')]),
        ('完整报价（测试数值：工时 120 CR、港供件 260 CR）：写盘失败 → 原位重试 → 只成交一次',
         [(PL, 'yt-own', '自备件报价：合计 120 CR，修后余额 710 CR', '确认彻修'), (PL, 'yt-fail-own', '写盘失败：什么都没动', '重试彻修'),
          (PL, 'yt-done-own', '完成：柜 0 / 2，余额 710 CR，账本一笔', '—')]),
        ('同一存档改用港供件（测试数值）：柜格不动',
         [(PL, 'yt-port', '港供件报价：合计 380 CR，修后余额 450 CR', '确认彻修'), (PL, 'yt-fail-port', '写盘失败：港供件报价原位保留', '重试彻修'),
          (PL, 'yt-done-port', '完成：柜仍 1 / 2，余额 450 CR', '—')])]
im = Image.new('RGB', (1860, 150 + 4 * (TH + 150)), BG); d = ImageDraw.Draw(im)
T(d, (40, 28), 'ART-UI-11 MAIN339 · 远望临停续运至石脊、船坞缺价不能成交（1080p）', 'Medium', 30)
T(d, (40, 78), '同一航次 BR-001（青禾至石脊食品直运 8 U，右推进受损 67%）。石脊落坪、交付并卸货、卸货、结算和退出重进为已有交付，路径与哈希见 transit-fields.md。', 'Regular', 18, SUB)
y = 130
for title, items in ROWS:
    T(d, (40, y), title, 'Medium', 22, ACC); y += 38
    for j, (folder, fid, cap, act) in enumerate(items):
        x = 40 + j * (TW + 26); im.paste(Image.open(os.path.join(folder, fid + '-1080.png')).convert('RGB').resize((TW, TH), Image.LANCZOS), (x, y))
        T(d, (x, y + TH + 8), cap, 'Regular', 17, SUB); T(d, (x, y + TH + 32), '主动作：' + act, 'Regular', 16, AMB if act != '—' and not act.startswith('—') else DIM)
    y += TH + 100
T(d, (40, y - 30), '玩家图不带标注：player/（rw-transit、yh-*、yt-*），correction/（9 张改正读数）。可点入口 emergency-sample.html。', 'Regular', 16, DIM)
im.crop((0, 0, im.size[0], y + 10)).save(os.path.join(W, 'm339-01-远望续运与船坞缺价.png')); print('M339_SHEET_OK')
