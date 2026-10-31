# ART-COMBAT-01-P1 (Claude): three CPU review boards - (1) the continuous sequence of all P1 shots; (2) P0 vs P1 at the same cameras (P0
# keyframes read from the frozen staging-p0 by path); (3) the rule and hold cases with the Codex fixture cross-check and the socket up-axis
# correction. All are CPU design images with synthetic events; lighting and glass are CPU approximations, not Unreal measurements.
# Usage: python c01p1_boards.py <work dir> <游戏 root> <font file (CJK)>
import sys, os, json
from PIL import Image, ImageDraw, ImageFont
WORK, ROOT, FONT = sys.argv[1:4]
KF = os.path.join(WORK, 'keyframes'); OUT = os.path.join(WORK, 'previews'); os.makedirs(OUT, exist_ok=True)
P0KF = os.path.join(ROOT, 'Starship-Interior/artifacts/gameplay-art/ART-COMBAT-01-visual-integration-v1/staging-p0/keyframes')
J = lambda n: json.load(open(os.path.join(WORK, 'data', n), encoding='utf-8'))
SEQ = J('shot-sequence.json')['cuts']; MET = J('metrics-p1.json')['shots']; CROSS = J('policy-crosscheck.json'); UP = J('socket-up-correction.json')
ISS = J('issues-p1.json')['issues']; LAY = J('layout-p1.json'); AUD = J('ui-audit-p1.json')['shots']
BG, FG, MUTED, ACC, WARN, ERR, OK_ = (14, 17, 21), (232, 236, 240), (150, 158, 168), (96, 210, 220), (240, 175, 70), (240, 100, 90), (120, 200, 130)
CAPTION = 'CPU 设计图（Cycles CPU + 冻结 UI-04 代码）；事件全部合成；照明与玻璃是 CPU 近似，不是 Unreal 实测；不代表射速、伤害或射界'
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


def tag(d, x, y, s, col=FG, sz=16):
    w = d.textlength(s, font=font(sz)); d.rectangle((x, y, x + w + 12, y + sz + 10), fill=(0, 0, 0)); d.text((x + 6, y + 4), s, font=font(sz), fill=col)


MODE = {'frame': '真实位置框', 'arrow': '屏外箭头', 'hidden': '不画', None: '—'}
REASON = {'true-centre-clipped': '裁切', 'actual-frustum-only': '真屏外 / 身后', 'state-gate': '门禁', 'own-hull-occlusion': '本船遮挡', 'under-ui': '在面板下',
          'direction-unknown': '方向未知'}
PAGE = {'compact': '六入口 + C/X/E，应对在意图坞', 'full': '完整导航页', None: '无导航页'}
# ---------------------------------------------------------------- board 1: the continuous sequence
cw, ch, cols = 560, 315, 4
rows = (len(SEQ) + cols - 1) // cols
im, d = canvas(2400, 130 + rows * (ch + 70) + 60, 'ART-COMBAT-01 P1 · 连续镜头（%d 个镜头，合计 %.0f 秒预演）' % (len(SEQ), SEQ[-1]['t0'] + SEQ[-1]['duration']),
               '外部默认轨道 / 座舱第一人称 / 玩家机位；门禁分支取 UI-04 的 N6 暂停、S3 保存失败、N5 终端；秒数只是剪辑长度，不是战斗计时')
for i, c in enumerate(SEQ):
    x = 40 + (i % cols) * (cw + 20); y = 130 + (i // cols) * (ch + 70); m = MET[c['shot']]
    im.paste(Image.open(os.path.join(KF, c['shot'] + '_1080.png')).resize((cw, ch), Image.LANCZOS), (x, y))
    tag(d, x, y, '%.0fs %s · %s' % (c['t0'], c['shot'], c['beat']), ACC)
    d.text((x, y + ch + 6), '%s · 目标 %s（%s） · %s' % ({'external': '外部', 'seated': '座舱', 'terminal': '终端'}[c['view']], MODE[m['policy']['mode']],
                                                   REASON.get(m['policy']['reason'], m['policy']['reason']), PAGE[m['pageMode']]), font=font(16), fill=FG)
    if c['branch']:
        d.text((x, y + ch + 30), '分支：%s' % {'pause': '暂停', 'save_failed': '保存失败', 'terminal': '终端', 'explicit page': '玩家打开导航页'}[c['branch']], font=font(16), fill=WARN)
im.save(os.path.join(OUT, 'C01P1-1-sequence.png'), optimize=True)
# ---------------------------------------------------------------- board 2: P0 vs P1, same cameras
pairs = [k for k in MET if MET[k].get('p0')]
pw, ph = 540, 304
im, d = canvas(2400, 130 + ((len(pairs) + 1) // 2) * (ph + 66) + 60, 'ART-COMBAT-01 · P0 → P1 同机位前后对照',
               'P0 关键帧按路径读自冻结 staging-p0；P1 同一相机、同一合成状态，只改导航页与目标规则；数字是 HUD 不透明面板压住目标像素的比例')
for i, k in enumerate(pairs):
    x = 40 + (i % 2) * (2 * pw + 80); y = 130 + (i // 2) * (ph + 66); m = MET[k]
    im.paste(Image.open(os.path.join(P0KF, k + '_720.png')).resize((pw, ph), Image.LANCZOS), (x, y))
    im.paste(Image.open(os.path.join(KF, k + '_720.png')).resize((pw, ph), Image.LANCZOS), (x + pw + 12, y))
    tag(d, x, y, 'P0 %s' % k, MUTED); tag(d, x + pw + 12, y, 'P1 %s' % k, ACC)
    before, after = m['p0']['hudOverTarget'], m.get('hudOverTarget')
    col = OK_ if after is not None and after <= before else ERR
    d.text((x, y + ph + 6), 'HUD 压目标 %.0f%% → %s · 目标 %s → %s' % (100 * before, ('%.0f%%' % (100 * after)) if after is not None else '—',
                                                               {'frame': '目标框', 'arrow': '箭头', None: '不画'}.get(m['p0']['targetElement'], m['p0']['targetElement']),
                                                               MODE[m['policy']['mode']]), font=font(17), fill=col)
im.save(os.path.join(OUT, 'C01P1-2-before-after.png'), optimize=True)
# ---------------------------------------------------------------- board 3: rules, holds, fixtures, socket correction
cases = [('S2-sea', '座舱：收起导航正文，六入口 + C/X/E，脱离 / 自卫进意图坞'), ('S2-sea-page', '玩家打开的导航页：不强关；面板上不画框线'),
         ('S3-occ', '本船遮挡：不画穿船框，威胁条与跟踪保留'), ('H-pause', '暂停：遭遇 HUD 与目标全部收起'),
         ('H-save', '保存失败：应对暂缓，C 键位给“重试保存 · C”'), ('S1-ext', '外部：C/X/E 一行放不下（红 = 超出部分，冲突上报）')]
im, d = canvas(2400, 130 + 2 * 420 + 30 + 34 + 26 * len(ISS) + 70, 'ART-COMBAT-01 P1 · 规则与门禁', '720p 标注图：洋红 = 不透明面板 / 保护区，青 = 真实投影框（裁切前），红 = 布局冲突超出部分')
for i, (k, t) in enumerate(cases):
    x = 40 + (i % 3) * 600; y = 130 + (i // 3) * 420
    im.paste(Image.open(os.path.join(KF, k + '_720_zones.png')).resize((580, 326), Image.LANCZOS), (x, y + 34))
    d.text((x, y), '%s · %s' % (k, t), font=font(17, True), fill=ACC)
tx, ty = 1860, 130
d.text((tx, ty), 'Codex 夹具对照', font=font(20, True), fill=ACC); ty += 34
d.text((tx, ty), '%d / %d 一致' % (CROSS['matched'], CROSS['total']), font=font(26, True), fill=OK_ if CROSS['matched'] == CROSS['total'] else ERR); ty += 44
for r in CROSS['results']:
    d.text((tx, ty), ('一致  ' if r['match'] else '差异  ') + r['id'], font=font(15), fill=FG if r['match'] else ERR); ty += 22
ty += 16
d.text((tx, ty), '插槽上方向更正', font=font(20, True), fill=WARN); ty += 32
up = UP['measured']['muzzle_l']['up']
for ln in ['实测 up = (%.0f, %.0f, %.0f)，即 −Z' % tuple(round(v) for v in up), 'socket-fix 曾预测 +Z，作废', '位置与 +X 前向已通过原生验证',
           '接口只用位置与前向，不改 FBX']:
    d.text((tx, ty), ln, font=font(15), fill=FG); ty += 22
ty += 16
d.text((tx, ty), '布局冲突（上报，不缩字）', font=font(20, True), fill=WARN); ty += 32
for c in LAY['conflicts']:
    nb = c['needByPt']; inner = next(a['actions']['innerWidth'] for a in AUD.values() if a['actions'])
    for ln in ['%s视角 C / X / E 一行' % {'external': '外部', 'seated': '座舱'}[c['view']], '可用宽 %g px（380 − 两侧 4）' % inner,
               '17 pt 需 %g，16 pt 需 %g' % (nb['17'], nb['16']), '下限 14 px（15.75 pt）仍需 %g' % nb['15.75'], '图中向左加宽示意，交 Codex 定']:
        d.text((tx, ty), ln, font=font(15), fill=FG); ty += 22
y = 130 + 2 * 420 + 30
d.text((40, y), '问题清单（P1）', font=font(20, True), fill=ACC); y += 34
for it in ISS:
    col = ERR if it['priority'] == 'P1' else WARN if it['priority'] == 'P2' else OK_ if it['priority'] in ('OK', 'RESOLVED') else MUTED
    d.text((40, y), '%s %s' % (it['id'], it['priority']), font=font(16, True), fill=col)
    d.text((250, y), it['title'][:120], font=font(16), fill=FG); y += 26
im.save(os.path.join(OUT, 'C01P1-3-rules-holds.png'), optimize=True)
print('C01P1_BOARDS_OK', flush=True)
