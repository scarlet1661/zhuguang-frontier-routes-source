# ART-UI-11 MAIN356 (Claude): review board - blocking fixes (no notice after the cart returned; F2 lands on 船坞), native data, next order at 启明港.
# Usage: python hn_sheets.py <work dir> <游戏 root> <ART-UI-11 dir>
import sys, os
from PIL import Image, ImageDraw, ImageFont
W, ROOT, K = sys.argv[1:4]
FONTS = os.path.join(ROOT, 'Starship-Interior', 'artifacts', 'freight-art-v132', 'fonts', 'HarmonyOS_Sans_SC', 'HarmonyOS_Sans_SC_%s.ttf')
font = lambda w, px: ImageFont.truetype(FONTS % w, int(px))
BG, INK, SUB, DIM, ACC, AMB = (14, 18, 22), (232, 238, 236), (170, 186, 186), (110, 126, 130), (94, 211, 197), (255, 181, 71)
def T(d, xy, s, w='Regular', px=18, col=INK): d.text(xy, s, font=font(w, px), fill=col)
P = lambda k, t: os.path.join(W, 'player', '%s-%s.png' % (k, t)); P5 = lambda k, t: os.path.join(K, 'staging-main355', 'player', '%s-%s.png' % (k, t))
im = Image.new('RGB', (1900, 3000), BG); d = ImageDraw.Draw(im)
def paste(img, x, y, w, h):
    im.paste(img.convert('RGB').resize((w, h), Image.LANCZOS), (x, y)); d.rectangle((x, y, x + w - 1, y + h - 1), outline=DIM, width=1)
T(d, (40, 26), 'ART-UI-11 MAIN356（候选 staging-main356）· 启明港：阻断修正、结算数据回填、结算后选择下一单', 'Medium', 28)
T(d, (40, 72), '沿用现有控件；结算数据取 MAIN356 原生运行（实收 910、余额 4871）；下一单的货量与报酬待工程数据；没有原图的背景（船坞页、接单后驶向远望站）用文字卡等原图。', 'Regular', 17, SUB)
y = 116; T(d, (40, y), '① 阻断修正：搬运车归位不是再次入账 → 已归位、账本两页去掉「交付完成」通知（左：355 冻结，右：本版）', 'Medium', 18, ACC); y += 32
CW, CH = 900, 220
for j, k in enumerate(('hv-unloaded', 'hv-ledger')):
    a = Image.open(P5(k, '1080')).crop((0, 0, 1920, 470)); b = Image.open(P(k, '1080')).crop((0, 0, 1920, 470))
    paste(a, 40, y, CW, CH); paste(b, 40 + CW + 20, y, CW, CH); T(d, (40, y + CH + 6), '355 ' + k + '：顶部「交付完成 · +____ CR」', 'Regular', 14, DIM)
    T(d, (40 + CW + 20, y + CH + 6), '356 ' + k + '：无通知（原生 unload-complete / ledger 状态）' + ('；账本数值为原生' if k == 'hv-ledger' else ''), 'Regular', 14, AMB); y += CH + 36
T(d, (40, y), 'E356-01：带伤的船按 F2、或从作业页点「查看新订单」，靠港页先开船坞（原生 / Switch298:205-210）；船坞页这一状态还没有原图，样板用文字卡，点「账本 5」「委托 2」继续。', 'Regular', 15, SUB); y += 40
T(d, (40, y), '② 结算数据（MAIN356 原生）：卸货开始时已保存结算，余额 4871；归位后不再出现结算通知', 'Medium', 18, ACC); y += 32
BW, BH = 900, 506
paste(Image.open(P('hv-unloading', '1080')), 40, y, BW, BH); T(d, (40, y + BH + 8), 'hv-unloading：结算 +910 CR · 卸货中；还要卸 8 U · 1 个货位', 'Regular', 15, SUB)
paste(Image.open(P('hv-ledger', '1080')), 40 + BW + 20, y, BW, BH); T(d, (40 + BW + 20, y + BH + 8), 'hv-ledger：910 / −402 / 0 / 508；508 / 4871 / 0；展开BR-003 结算单', 'Regular', 15, SUB)
y += BH + 48; T(d, (40, y), '③ 结算后选择下一单：查看新订单 →（船坞）→ 委托 2 → 比较 → 接取', 'Medium', 18, ACC); y += 32
for j, (k, cap) in enumerate((('hv-orders-a', '默认选中精密仪器转运 → 远望站（排序第一）'), ('hv-orders-b', '对照石脊矿场备件补给 → 石脊矿港'))):
    paste(Image.open(P(k, '1080')), 40 + j * (BW + 20), y, BW, BH); T(d, (40 + j * (BW + 20), y + BH + 8), k + '：' + cap, 'Regular', 15, SUB)
y += BH + 44
paste(Image.open(P('hv-taken-b', '1080')), 40, y, BW, BH); T(d, (40, y + BH + 8), 'hv-taken-b：本趟委托 · 已接单 · 一键装货（原生在途图，驾驶仪「石脊矿港」与去向一致）', 'Regular', 15, SUB)
x3 = 40 + BW + 30
for i, l in enumerate(['本港八单：起点在启明港且可接的三单在前（精密仪器转运、', '青禾地表补给、石脊矿场备件补给），其次四单，', '温室循环泵补给此时不可接，排最后（测试档：地区补给已满）。',
                       '去向只写固定去向；货量、等级、风险、报酬待工程数据。', '接取精密仪器转运后驾驶仪应指向远望站，没有原图：文字卡。', '一键装货之后沿用麦穗已验的装货流程。',
                       '列表背景下半取启明港结算后的原生账本图（驾驶仪「启明港」），', '不改写任何舱外文字。',
                       '自营交易：「交易 1」进文字卡（持货 0 U、余额 4871），', '报价 / 确认 / 装货沿用已验交易页，启明港价格待数据。']):
    T(d, (x3, y + 10 + i * 28), l, 'Regular', 15, SUB)
y += BH + 44; T(d, (40, y), '720p', 'Medium', 18, ACC); y += 32
TW, TH = 445, 250
for j, k in enumerate(('hv-unloaded', 'hv-ledger', 'hv-orders-a', 'hv-taken-b')):
    x = 40 + j * (TW + 13); paste(Image.open(P(k, '720')), x, y, TW, TH); T(d, (x, y + TH + 6), k + '-720', 'Regular', 14, DIM)
y += TH + 40
T(d, (40, y), '入口 haven-next.html（短流程）、next-order.html（麦穗起的整条链）；数据出处、待原图清单与开发日志见 haven-next-fields.md。', 'Regular', 16, DIM)
im.crop((0, 0, im.size[0], y + 40)).save(os.path.join(W, 'm356-01-启明港结算后接下一单.png')); print('M356_SHEET_OK')
