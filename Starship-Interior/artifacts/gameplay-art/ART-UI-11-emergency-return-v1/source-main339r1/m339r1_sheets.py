# ART-UI-11 MAIN339 r1 (Claude): one labelled review board - 远望临停续运 through 石脊 unloading, settlement and reload on the same voyage, and
# the shipyard flow with the 限速 badge until the repair. Player frames stay unannotated. Usage: python m339r1_sheets.py <ART-UI-11 dir> <work dir> <游戏 root>
import sys, os
from PIL import Image, ImageDraw, ImageFont
K, W, ROOT = sys.argv[1:4]
FONTS = os.path.join(ROOT, 'Starship-Interior', 'artifacts', 'freight-art-v132', 'fonts', 'HarmonyOS_Sans_SC', 'HarmonyOS_Sans_SC_%s.ttf')
font = lambda w, px: ImageFont.truetype(FONTS % w, int(px))
BG, INK, SUB, DIM, ACC, AMB = (14, 18, 22), (232, 238, 236), (170, 186, 186), (110, 126, 130), (94, 211, 197), (255, 181, 71)
def T(d, xy, s, w='Regular', px=18, col=INK): d.text(xy, s, font=font(w, px), fill=col)
TW, TH = 576, 324
PL = os.path.join(W, 'player'); P0 = os.path.join(K, 'staging-p0', 'player')
BH = os.path.join(ROOT, 'Starship-Interior', 'artifacts', 'gameplay-art', 'ART-UI-07-berth-handoff-v1', 'staging-p0', 'keyframes', '1080')
ROWS = [('远望站临停 → 续运（同一航次 BR-001：8 U 食品、右推进受损 → 标签栏「限速」）',
         [(PL, 'rw-transit', '新：F2 委托 2 · 货物仍在船上，未交付', '续运至石脊矿港'), (P0, 'k7-contract', '引用 staging-p0：离港，导航目的地石脊矿港', '—（导航中）'),
          (BH, 'k04-berthed', '等价交付：F1 牌「交付并卸货」（另一航次 BR-002，不是本航次读数）', '交付并卸货')]),
        ('石脊矿港：交付后的结果，一次结算，退出重进仍是这一笔',
         [(PL, 'rs-unload-start', '新：结算 +1617 CR · 卸货中；还要卸 8 U · 1 个货位；在船 8 / 24 U', '—（卸货中）'),
          (PL, 'rs-unload-done', '新：已归位 · 已入库 8 U；在船 0 / 24 U；交付完成 · +1617 CR', '查看新订单'),
          (PL, 'rs-reload-ledger', '新：已载入 · 石脊矿港；最近结算 1617 CR；余额 1617 CR；BR-001', '—（核对）')]),
        ('启明港船坞（E339-01 同前）：受损期间「限速」，彻修完成后消失',
         [(PL, 'yh-own', '价格未定：确认置灰，旁边写原因', '取消报价 / 改用港供件'), (PL, 'yt-fail-own', '测试数值：写盘失败，原位重试', '重试彻修'),
          (PL, 'yt-done-own', '测试数值：彻修完成，只成交一次；「限速」消失', '—')])]
im = Image.new('RGB', (1860, 150 + 3 * (TH + 150)), BG); d = ImageDraw.Draw(im)
T(d, (40, 28), 'ART-UI-11 MAIN339 r1 · 远望临停续运到石脊：卸完 8 U、一次结算、退出重进（1080p）', 'Medium', 30)
T(d, (40, 78), '数据取自同一航次（Codex 原生 Emergency339：右推进 0.6666 有破口、截击后余额 0、回执 1687 / 70 / 1617）。底图是现装 F3 卸货和 F2 账本实拍，只换本航次的读数。', 'Regular', 18, SUB)
y = 130
for title, items in ROWS:
    T(d, (40, y), title, 'Medium', 22, ACC); y += 38
    for j, (folder, fid, cap, act) in enumerate(items):
        x = 40 + j * (TW + 26); p = os.path.join(folder, fid + ('.png' if folder == BH else '-1080.png'))
        im.paste(Image.open(p).convert('RGB').resize((TW, TH), Image.LANCZOS), (x, y))
        if folder == BH: d.rectangle((x, y, x + TW - 1, y + TH - 1), outline=DIM, width=2)
        T(d, (x, y + TH + 8), cap, 'Regular', 16, SUB); T(d, (x, y + TH + 32), '主动作：' + act, 'Regular', 16, AMB if not act.startswith('—') else DIM)
    y += TH + 100
T(d, (40, y - 30), '玩家图不带标注：player/。灰框为等价交付（另一航次），不是本包画面；路径与 SHA256 见 transit-fields-r1.md。可点入口 emergency-sample.html。', 'Regular', 16, DIM)
im.crop((0, 0, im.size[0], y + 10)).save(os.path.join(W, 'm339r1-01-远望续运到石脊结算.png')); print('M339R1_SHEET_OK')
