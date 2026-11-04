# ART-UI-11 MAIN342 (Claude): one labelled review board for 派轮机员抢修 → 隔离后接手 - the new F3 frames (1080p), the 系统诊断台 screens,
# the drill robot captures reused by path, and the kit / save timeline. Usage: python tk_sheets.py <work dir> <游戏 root>
import sys, os
from PIL import Image, ImageDraw, ImageFont
W, ROOT = sys.argv[1:3]
FONTS = os.path.join(ROOT, 'Starship-Interior', 'artifacts', 'freight-art-v132', 'fonts', 'HarmonyOS_Sans_SC', 'HarmonyOS_Sans_SC_%s.ttf')
font = lambda w, px: ImageFont.truetype(FONTS % w, int(px))
BG, INK, SUB, DIM, ACC, AMB = (14, 18, 22), (232, 238, 236), (170, 186, 186), (110, 126, 130), (94, 211, 197), (255, 181, 71)
def T(d, xy, s, w='Regular', px=18, col=INK): d.text(xy, s, font=font(w, px), fill=col)
PL = os.path.join(W, 'player'); SA = os.path.join(ROOT, 'Starship-Unreal-Lab', 'Automation', 'Evidence', 'ShippingAcceptance')
PATCH = os.path.join(SA, '20261103-120013-playable273-patch1080-767e3c72'); DW = os.path.join(SA, '20261104-105254-playable273-drivework1080-3f69e4e2')
TW, TH = 576, 324
im = Image.new('RGB', (1860, 2300), BG); d = ImageDraw.Draw(im)
T(d, (40, 28), 'ART-UI-11 MAIN342 · 派轮机员抢修 → 隔离后接手（正式货运提案，1080p）', 'Medium', 30)
T(d, (40, 78), '同一航次：石脊矿港，右推进 67%（上限 170 m/s），港口买到 1 件抢修包。一件包、一份工单：授权时预留，旁路完成时扣一次。', 'Regular', 18, SUB)
y = 120
ROWS = [('F3 决策帧（新）', [('tk-choose-1080.png', '派人还是自己修：柜内 1 件', '派轮机员抢修', False), ('tk-auth-1080.png', '轮机员已到诊断台：授权用这件', '授权使用抢修包', False),
                           ('tk-robot-1080.png', '隔离后：0% · 正在接通旁路，件已预留', '— 离座接手（可选）', False)]),
        ('机器人动作（演练实拍，照用）', [(os.path.join(PATCH, 'patch-station.png'), '到岗等授权', '—', True), (os.path.join(PATCH, 'patch-midreach.png'), '隔离受损侧', '—', True),
                              (os.path.join(PATCH, 'patch-stowed.png'), '接手后收回，台前停在「已隔离」', '—', True)]),
        ('系统诊断台（1024 × 512 舱内屏，两档相同）', [('dv-takeover.png', '接手抢修：旁路由你重接', '1 接手抢修', False), ('dv-isolated.png', '已隔离：接通应急旁路', '1 接通应急旁路', False),
                                          ('dv-bypass.png', '站在台前 4 秒', '—', False)]),
        ('存档失败与重进', [('dv-savefail.png', '旁路完成时存档失败：件未扣、仍预留', '1 重试保存', False), ('tk-reload-1080.png', '退出重进：回到正在接通旁路，同一件', '离座检修', False),
                       ('dv-done.png', '旁路完成：扣件一次，83% · 临修', '—', False)])]
for title, row in ROWS:
    T(d, (40, y), title, 'Medium', 22, ACC); y += 38
    for j, (p, cap, act, eq) in enumerate(row):
        x = 40 + j * (TW + 26); src = p if os.path.isabs(p) else os.path.join(PL, p); pic = Image.open(src).convert('RGB')
        if pic.size == (1024, 512): canvas = Image.new('RGB', (TW, TH), (0, 0, 0)); sm = pic.resize((TW, TW // 2), Image.LANCZOS); canvas.paste(sm, (0, (TH - TW // 2) // 2)); pic = canvas
        else: pic = pic.resize((TW, TH), Image.LANCZOS)
        im.paste(pic, (x, y))
        if eq: d.rectangle((x, y, x + TW - 1, y + TH - 1), outline=DIM, width=2)
        T(d, (x, y + TH + 8), cap, 'Regular', 16, DIM if eq else SUB); T(d, (x, y + TH + 30), '主动作：' + act, 'Regular', 16, AMB if not act.startswith('—') else DIM)
    y += TH + 70
T(d, (40, y), '抢修包与存档', 'Medium', 22, ACC); y += 36
LINES = ['授权使用抢修包　→ 建工单（执行者：轮机员），预留柜内那件：柜内仍 1 件「已预留」，备件柜拒绝领出　【存档 1】',
         '离座接手 → 诊断台「1 接手抢修」　→ 执行者改为你，阶段退回「已隔离」，预留不变，轮机员收回　【存档 2】',
         '1 接通应急旁路　→ 正在接通旁路（站在台前 4 秒）　【存档 3】',
         '旁路完成　→ 扣件一次（kit_install），柜内 0 件，右推进 83% · 临修，上限 175 m/s　【存档 4】',
         '存档 4 失败　→ 件未扣、仍预留，台前「1 重试保存」；此时退出重进　→ 读回存档 3：F3「离座检修」，回台再站 4 秒，只扣一次',
         '不接手　→ 轮机员自己接通旁路，同样在完成时扣一次；操作数：派人 1 + 授权 1 = 2；接手路径 5；自己修（现装）3']
for l in LINES: T(d, (40, y), l, 'Regular', 17, SUB); y += 30
y += 10; T(d, (40, y), '玩家图不带标注：player/。灰框为等价交付（演练实拍，左推进）。入口 takeover-sample.html；字段映射与待工程状态见 takeover-fields.md。', 'Regular', 16, DIM)
im.crop((0, 0, im.size[0], y + 40)).save(os.path.join(W, 'm342-01-派人抢修与接手.png')); print('M342_SHEET_OK')
