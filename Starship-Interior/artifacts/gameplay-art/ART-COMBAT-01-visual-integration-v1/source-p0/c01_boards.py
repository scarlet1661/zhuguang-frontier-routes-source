# ART-COMBAT-01-P0 (Claude): two CPU review boards from the keyframes and data - (1) the five beats in both installed views (plus the S3
# player-dragged orbit) with what the UI-04 model shows; (2) readability: 720p crops of the measured problems, the chase-distance size
# ladder and the prioritised issues. Both say they are CPU design images with synthetic events, not Unreal / GPU evidence.
# Usage: python c01_boards.py <work dir> <font file (CJK)>
import sys, os, json
from PIL import Image, ImageDraw, ImageFont
WORK, FONT = sys.argv[1:3]
KF = os.path.join(WORK, 'keyframes'); OUT = os.path.join(WORK, 'previews'); os.makedirs(OUT, exist_ok=True)
J = lambda n: json.load(open(os.path.join(WORK, 'data', n), encoding='utf-8'))
SCN = J('scenario.json'); CAM = {s['id']: s for s in J('cameras.json')['shots']}; MET = J('metrics.json'); ISS = J('issues.json')['issues']; LAD = J('distance-ladder.json')['rows']
BG, FG, MUTED, ACC, WARN, ERR, GRID = (14, 17, 21), (232, 236, 240), (150, 158, 168), (96, 210, 220), (240, 175, 70), (240, 100, 90), (48, 54, 62)
CAPTION = 'CPU 设计图（Blender Cycles CPU + 冻结 UI-04 代码绘制 HUD）；所有遭遇事件均为合成演示，无后端；不是 Unreal / GPU 实机，不代表射速、伤害或射界'
_f = {}


def font(sz, bold=False):
    k = (sz, bold)
    if k not in _f:
        p = FONT.replace('msyh.ttc', 'msyhbd.ttc') if bold and os.path.isfile(FONT.replace('msyh.ttc', 'msyhbd.ttc')) else FONT
        _f[k] = ImageFont.truetype(p, sz)
    return _f[k]


def canvas(w, h, title, sub):
    im = Image.new('RGB', (w, h), BG); d = ImageDraw.Draw(im)
    d.text((40, 24), title, font=font(34, True), fill=FG); d.text((40, 74), sub, font=font(19), fill=MUTED); d.text((40, h - 40), CAPTION, font=font(17), fill=MUTED)
    return im, d


def tag(d, x, y, s, col=FG, sz=18):
    w = d.textlength(s, font=font(sz)); d.rectangle((x, y, x + w + 14, y + sz + 12), fill=(0, 0, 0)); d.text((x + 7, y + 5), s, font=font(sz), fill=col)


VZ = {'external': '外部（默认轨道）', 'seated': '座舱第一人称'}
EL = {'frame': '目标框', 'arrow': '屏外箭头', None: '不画目标'}
# ---------------------------------------------------------------- board 1: the sequence
W, cw, ch = 2400, 760, 428
im, d = canvas(W, 140 + 5 * (ch + 92) + 70, 'ART-COMBAT-01 首次自卫遭遇 · 整体视觉联调预演 P0（五个阶段 × 两种视角）',
               'GP007 拦截艇 · GP008 效果 · GP009 / UI-04 HUD · GP010 炮塔（T2，P1 + 炮口插槽修正）· K-01 现导入船体；HUD 内容由 UI-04 fix2 参考模型按合成状态算出')
y = 130
for b in SCN['beats']:
    d.text((40, y), '%s %s' % (b['id'], b['zh']), font=font(24, True), fill=ACC)
    d.text((40 + d.textlength('%s %s' % (b['id'], b['zh']), font=font(24, True)) + 18, y + 4),
           'UI-04 状态 %s · 拦截艇距船心 %g m · 炮塔 %s（S %.2f）· 合成事件：%s' % (b['uiState'], b['target']['rangeFromOrbitCentreM'], b['turret']['phase'], b['turret']['stowS'],
                                                                 '、'.join(e['kind'] for e in b['events'])), font=font(17), fill=MUTED)
    y += 38
    cells = [('%s-ext' % b['id']), ('%s-sea' % b['id'])] + (['S3-orb'] if b['id'] == 'S3' else [])
    for i, sid in enumerate(cells):
        x = 40 + i * (cw + 20); kf = Image.open(os.path.join(KF, sid + '_1080.png')).resize((cw, ch), Image.LANCZOS); im.paste(kf, (x, y))
        c = CAM[sid]; m = MET['shots'][sid]
        lab = (VZ[c['view']] if c['camera'] == 'default' else '外部 · 玩家拖拽机位（非默认）') + ' · 目标 %.0f m · %s' % (c['distanceToTargetM'], EL[m['targetElement']])
        tag(d, x, y, lab, FG, 17)
    if b['id'] != 'S3':
        x = 40 + 2 * (cw + 20); h = MET['hud']['%s-ext' % b['id']]
        rows = [('威胁条', h['strip'] or '隐藏'), ('应对面板', h['intent'] or '收起'), ('通知', h['toast'] or '无'), ('世界表现', '、'.join(h['world']) or '—'),
                ('外部 / 座舱目标', '%s / %s' % (EL[MET['shots']['%s-ext' % b['id']]['targetElement']], EL[MET['shots']['%s-sea' % b['id']]['targetElement']])),
                ('HUD 压目标（外部）', '%.0f%%' % (100 * MET['shots']['%s-ext' % b['id']]['hudOverTarget'])),
                ('HUD 压目标（座舱）', '%.0f%%' % (100 * MET['shots']['%s-sea' % b['id']]['hudOverTarget']))]
        d.rectangle((x, y, x + cw, y + ch), outline=GRID, width=2); yy = y + 16
        for k, v in rows:
            d.text((x + 16, yy), k, font=font(17), fill=MUTED)
            words, line, lines = list(v), '', []
            for ch_ in words:
                if d.textlength(line + ch_, font=font(17)) > cw - 200:
                    lines.append(line); line = ch_
                else:
                    line += ch_
            lines.append(line)
            for ln in lines:
                d.text((x + 180, yy), ln, font=font(17), fill=FG); yy += 26
            yy += 8
    y += ch + 54
im.save(os.path.join(OUT, 'C01-1-sequence.png'), optimize=True)
# ---------------------------------------------------------------- board 2: readability
im, d = canvas(2400, 1220, 'ART-COMBAT-01 · 可读性、遮挡与问题清单', '720p 局部均取自 *_720_zones（洋红 = 现装保护区，青 = 目标框可用区，蓝 = 目标像素，黄 = 炮火 / 尾焰核心像素）')
crops = [('S2-sea', (820, 120, 1280, 420), 'C01-I01 座舱：目标被导航页盖住（%.0f%%）' % (100 * MET['shots']['S2-sea']['hudOverTarget'])),
         ('S1-ext', (500, 0, 960, 300), 'C01-I02 外部默认：箭头压在可见目标上（%.0f%%）' % (100 * MET['shots']['S1-ext']['hudOverTarget'])),
         ('S3-ext', (340, 20, 800, 320), 'C01-I03 炮火核心像素：敌 %d / 我 %d / 命中 %d' % (MET['shots']['S3-ext']['cuePixels']['enemy'], MET['shots']['S3-ext']['cuePixels']['own'],
                                                                            MET['shots']['S3-ext']['cuePixels']['hit'])),
         ('S3-orb', (430, 100, 890, 400), '拖拽机位：目标框正常，HUD 不压目标')]
x0, y0 = 40, 120
for i, (sid, box, title) in enumerate(crops):
    x = x0 + (i % 2) * 700; y = y0 + (i // 2) * 500
    cr = Image.open(os.path.join(KF, sid + '_720_zones.png')).crop(box).resize((680, int(680 * (box[3] - box[1]) / (box[2] - box[0]))), Image.LANCZOS)
    im.paste(cr, (x, y + 34)); d.text((x, y), title, font=font(19, True), fill=WARN if 'C01-I0' in title else ACC)
tx = 1460; ty = 120
d.text((tx, ty), '追逐距离尺寸（名义值，沿视线；外部 FOV 52° / 座舱 FOV 76°）', font=font(19, True), fill=ACC); ty += 38
hdr = ['视角', '距离', '艇长 px 1080/720', '曳光宽 px 1080/720', '炮口长 px']
ws = [150, 90, 210, 230, 120]
cx = tx
for h_, w_ in zip(hdr, ws):
    d.text((cx, ty), h_, font=font(16, True), fill=MUTED); cx += w_
ty += 30
for r in LAD:
    cx = tx; vals = ['外部' if r['view'] == 'external' else '座舱', '%g m' % r['distanceM'], '%.0f / %.0f' % (r['gp007LengthPx1080'], r['gp007LengthPx720']),
                    '%.2f / %.2f' % (r['tracerWidthPx1080'], r['tracerWidthPx720']), '%.0f' % r['muzzleLengthPx1080']]
    for j, (v, w_) in enumerate(zip(vals, ws)):
        col = ERR if j == 3 and r['tracerWidthPx720'] < 1.0 else WARN if j == 3 and r['tracerWidthPx720'] < 2.0 else FG
        d.text((cx, ty), v, font=font(16), fill=col); cx += w_
    ty += 26
ty += 24
d.text((tx, ty), '问题清单（MAIN249：只有接口 / 碰撞 / 正常视距可列阻断）', font=font(19, True), fill=ACC); ty += 36
for it in ISS:
    col = ERR if it['priority'] == 'P1' else WARN if it['priority'] == 'P2' else (120, 200, 130) if it['priority'] == 'OK' else MUTED
    head = '%s %s%s' % (it['id'], it['priority'], ' · 阻断候选' if it['blockingCandidate'] else '')
    d.text((tx, ty), head, font=font(16, True), fill=col)
    words, line, lines = list(it['title']), '', []
    for ch_ in words:
        if d.textlength(line + ch_, font=font(16)) > 2400 - tx - 230:
            lines.append(line); line = ch_
        else:
            line += ch_
    lines.append(line)
    for ln in lines:
        d.text((tx + 190, ty), ln, font=font(16), fill=FG); ty += 24
    ty += 8
im.save(os.path.join(OUT, 'C01-2-readability.png'), optimize=True)
print('C01_BOARDS_OK', flush=True)
