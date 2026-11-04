# ART-UI-11 MAIN340 (Claude): one labelled review board - the same Ⅲ contract at 青禾 under 受损 / 临修 / 彻修, the Ⅰ contrast, and the
# existing deliveries for the actions around the choice (field patch, yard repair). Usage: python rd_sheets.py <ART-UI-11 dir> <work dir> <游戏 root>
import sys, os
from PIL import Image, ImageDraw, ImageFont
K, W, ROOT = sys.argv[1:4]
FONTS = os.path.join(ROOT, 'Starship-Interior', 'artifacts', 'freight-art-v132', 'fonts', 'HarmonyOS_Sans_SC', 'HarmonyOS_Sans_SC_%s.ttf')
font = lambda w, px: ImageFont.truetype(FONTS % w, int(px))
BG, INK, SUB, DIM, ACC, AMB = (14, 18, 22), (232, 238, 236), (170, 186, 186), (110, 126, 130), (94, 211, 197), (255, 181, 71)
def T(d, xy, s, w='Regular', px=18, col=INK): d.text(xy, s, font=font(w, px), fill=col)
TW, TH = 576, 324
PL = os.path.join(W, 'player'); GA = os.path.join(ROOT, 'Starship-Interior', 'artifacts', 'gameplay-art')
EQ1 = os.path.join(GA, 'ART-COMBAT-06-drive-repair-v1', 'staging-p0', 'player', 'pod-F2-1080.png')
EQ2 = os.path.join(K, 'staging-main339r1', 'player', 'yt-done-own-1080.png')
ROWS = [('同一份Ⅲ委托（青禾至石脊食品直运），三种推进状态', [(os.path.join(PL, 'rd-damaged-1080.png'), '受损 67%：上限 170 m/s，柜 0 / 2，加两行和一句', False),
                                                (os.path.join(PL, 'rd-patched-1080.png'), '临修 83%：上限 175 m/s，柜 0 / 2（抢修包已装上）', False),
                                                (os.path.join(PL, 'rd-repaired-1080.png'), '彻修：现装页面，无「限速」，不加行', False)]),
        ('对照：伤情不影响时不提示；接单前可做的两件事是已有交付', [(os.path.join(PL, 'rd-damaged-low-1080.png'), '受损 + Ⅰ 委托（去启明港，无截击）：不加行', False),
                                                    (EQ1, '等价交付：推进舱临修（ART-COMBAT-06 pod-F2）', True), (EQ2, '等价交付：启明港彻修完成（staging-main339r1 yt-done-own）', True)])]
im = Image.new('RGB', (1860, 150 + 2 * (TH + 150)), BG); d = ImageDraw.Draw(im)
T(d, (40, 28), 'ART-UI-11 MAIN340 · 带伤再出航：青禾地表港 F2 接单前（1080p）', 'Medium', 30)
T(d, (40, 78), '推力、柜内件数与委托风险取自同一份状态：受损 = 食品航次原生存档；临修 = FieldPatch337（买 1 件装上）；彻修 = 船坞港供件彻修。接单条件照现装，伤情不加阻挡。', 'Regular', 18, SUB)
y = 130
for title, items in ROWS:
    T(d, (40, y), title, 'Medium', 22, ACC); y += 38
    for j, (p, cap, eq) in enumerate(items):
        x = 40 + j * (TW + 26); im.paste(Image.open(p).convert('RGB').resize((TW, TH), Image.LANCZOS), (x, y))
        if eq: d.rectangle((x, y, x + TW - 1, y + TH - 1), outline=DIM, width=2)
        T(d, (x, y + TH + 8), cap, 'Regular', 16, SUB if not eq else DIM)
    y += TH + 70
T(d, (40, y - 10), '玩家图不带标注：player/。灰框为等价交付，不是本包画面。可点入口 redepart-sample.html；字段与出处 redepart-fields.md。', 'Regular', 16, DIM)
im.crop((0, 0, im.size[0], y + 30)).save(os.path.join(W, 'rd-01-带伤再出航.png')); print('RD_SHEET_OK')
