# ART-UI-11 p1 · 启明港船坞流程 (Claude): one labelled review board - 自备件 and 港供件 lines through one write failure to the single receipt.
# Player frames stay unannotated (player/ and the ART-UI-10 originals). Usage: python yp_sheets.py <游戏 root> <work dir>
import sys, os
from PIL import Image, ImageDraw, ImageFont
ROOT, W = sys.argv[1:3]
FONTS = os.path.join(ROOT, 'Starship-Interior', 'artifacts', 'freight-art-v132', 'fonts', 'HarmonyOS_Sans_SC', 'HarmonyOS_Sans_SC_%s.ttf')
UI10 = os.path.join(ROOT, 'Starship-Interior', 'artifacts', 'gameplay-art', 'ART-UI-10-damaged-return-v1', 'staging-yardquote', 'player')
font = lambda w, px: ImageFont.truetype(FONTS % w, int(px))
BG, INK, SUB, DIM, ACC, AMB = (14, 18, 22), (232, 238, 236), (170, 186, 186), (110, 126, 130), (94, 211, 197), (255, 181, 71)
def T(d, xy, s, w='Regular', px=18, col=INK): d.text(xy, s, font=font(w, px), fill=col)
TW, TH = 576, 324
ROWS = [('自备件：确认 → 写盘失败（原位重试）→ 彻修完成，只扣一次、记一笔', [('yq-own', True, 'UI-10 原图：自备件报价', '确认彻修'), ('yd-fail-own', False, '写盘失败：什么都没动，主动作变为重试', '重试彻修'),
                                                     ('yd-done-own', False, '完成：柜 0 / 2，回执一份，已记入账本', '—')]),
        ('港供件（同一份存档改用）：确认 → 写盘失败 → 重试 → 完成，柜格不动', [('yd-port', False, '改用港供件：自备件「不用」，价格留空', '确认彻修'), ('yd-fail-port', False, '写盘失败：港供件报价原位保留', '重试彻修'),
                                                          ('yd-done-port', False, '完成：柜仍 1 / 2，回执一份', '—')]),
        ('其余：取消报价不扣任何东西；另两份 UI-10 原图作参照', [('yd-cancel', False, '取消报价：右栏回到机组详情', '查看报价'), ('yq-port', True, 'UI-10 原图：柜内无件的另一份存档', '—'),
                                               ('yq-short', True, 'UI-10 原图：余额不足', '—')])]
im = Image.new('RGB', (1860, 150 + 3 * (TH + 150)), BG); d = ImageDraw.Draw(im)
T(d, (40, 28), 'ART-UI-11 p1 · 启明港船坞：自备件或港供件、写盘失败后原位重试、成功只扣一次并记一笔（1080p）', 'Medium', 30)
T(d, (40, 78), '船坞页沿用 UI-10 A 线存档（左推进限功 69%、柜 1 / 2、余额 830 CR）；本例实测为右推进 67%，接入时按实际侧与数值显示。价格未定，留空。', 'Regular', 18, SUB)
y = 130
for title, items in ROWS:
    T(d, (40, y), title, 'Medium', 22, ACC); y += 38
    for j, (fid, reuse, cap, act) in enumerate(items):
        x = 40 + j * (TW + 26); p = os.path.join(UI10 if reuse else os.path.join(W, 'player'), fid + '-1080.png')
        im.paste(Image.open(p).convert('RGB').resize((TW, TH), Image.LANCZOS), (x, y))
        T(d, (x, y + TH + 8), cap, 'Regular', 17, SUB); T(d, (x, y + TH + 32), '主动作：' + act, 'Regular', 16, AMB if act != '—' else DIM)
    y += TH + 100
T(d, (40, y - 30), '玩家图不带标注：p1 自有 6 张在 player/，UI-10 原图按原路径引用。可点入口 emergency-sample.html，字段与按钮映射 yard-fields.md。', 'Regular', 16, DIM)
im.crop((0, 0, im.size[0], y + 10)).save(os.path.join(W, 'yp-01-船坞流程.png')); print('YP_SHEET_OK')
