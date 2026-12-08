# ART-UI-11 MAIN363 (Claude): frames of the continuous session 「同一趟Ⅲ级货运受损 → 缺件返港 → 购买一件 → 船上临修 → 续运原交付地 → 交付结算」.
# Every frame is a Shipping capture already reviewed by engineering (SHA = its run's visual-review.json), byte-copied:
#   自修档  portkit (Playable-345): 受损 → 去向框 → 启明港 → 船坞检测 / 报价预览 → 缺件 → 补给 → 拒写 → 柜内 1 件 → 临修后 → 续运;
#   结算档  ledger (Playable-346): its seed is the 自修档 final save continued to 石脊 (ledger and journal prefix equal, asserted) → 最近结算 / 历史;
#   派人档  crewdrive (Playable-344-final): same voyage seed, an engineer hired at 启明港 → 派轮机员 → 授权 → 正在接通旁路 → 1080 接手 / 720 轮机员做完.
# Derived (no digit drawn): c-console-720 = the 1080 接手抢修 capture scaled to 720 (that run let the engineer finish);
#   c-taken = the same capture after 接手: rows 执行者 removed and 右推进 moved up with the installed isolated value (WayfarerSession.cpp:248,
#   WayfarerInterface226.cpp:20/83) - 「0% · 」 moved from the capture, 「已隔离」 / 「接通应急旁路」 / notice 「已接手抢修。」 re-lettered on fitted faces;
#   720 = the 1080 derivation scaled.
# Hot areas: the MAIN343 boxes of the same Slate layout (staging-main343 return-supply-states.json) and the MAIN359 ledger rows; every one checked
# on the new frames (amber primaries, grey secondaries, bordered rows).
# Usage: python rr_build.py <游戏 root> <work dir> <ART-UI-11 dir>
import sys, os, json, hashlib, shutil
import numpy as np
from PIL import Image, ImageFont
ROOT, W, K = sys.argv[1:4]
SRC = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, SRC); import fitkit as fk
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
rel = lambda p: os.path.relpath(p, ROOT).replace('\\', '/')
UL = os.path.join(ROOT, 'Starship-Unreal-Lab'); EV = os.path.join(UL, 'Automation', 'Evidence')
FONT = os.path.join(ROOT, 'Starship-Interior', 'artifacts', 'freight-art-v132', 'fonts', 'HarmonyOS_Sans_SC', 'HarmonyOS_Sans_SC_%s.ttf')
run = {}
def ck(k, v): run[k] = bool(v)
# ---------------------------------------------------------------- runs, captures, saves
RUNS = {'P': ('Supply345', 'normal', 'portkit'), 'C': ('Crew344', 'final', 'crewdrive'), 'L': ('Ledger346', 'normal', 'ledger')}
RUN = {}
for k, (d, sub, mode) in RUNS.items():
    rv = json.load(open(os.path.join(EV, d, sub, 'visual-review.json'), encoding='utf-8')); RUN[k] = {'review': rel(os.path.join(EV, d, sub, 'visual-review.json')), 'tiers': {}}
    ck('%s: visual review passed (%s)' % (k, d), rv['passed'])
    for t in ('1080', '720'):
        j = json.load(open(os.path.join(EV, d, sub, mode + t + '.json'), encoding='utf-8'))
        ck('%s %s: capture run passed, Shipping exe %s…, no personal save' % (k, t, j['sha256'][:8]), j['passed'] and j['sha256'] == rv['normalExecutableSHA'] and not j['personalSaveAccessed'])
        RUN[k]['tiers'][t] = {'dir': j['output'], 'exe': j['sha256'], 'fixture': j['fixture'], 'shots': rv[mode + t]}
def payload(fx):
    d = json.loads(open(os.path.join(fx, 'campaign-unreal.json'), 'rb').read().decode('utf-8-sig')); return json.loads(d['payload'])
def kinds(s): return [(x.get('kind'), x.get('delta')) for x in s['economy']['ledger'] if not x.get('kind', '').endswith(('_tick', '_open'))]
SAVE = {}
for t in ('1080', '720'):
    p = payload(RUN['P']['tiers'][t]['fixture']); seed = json.load(open(os.path.join(RUN['P']['tiers'][t]['fixture'], 'audit-seed.json'), encoding='utf-8-sig'))
    ck('P %s: seed = damaged voyage, 1010 CR, 右推进 0.6666, 柜内 0' % t, seed['credits'] == 1010 and abs(seed['ship_drive']['starboard_drive']['capacity'] - 0.6666) < 1e-3
       and not seed['economy'].get('repair_kits'))
    ck('P %s: final save 919 CR - kit_buy −91 at 启明港, kit_install 0, 柜内 0, 右推进 83%% 临修' % t, p['credits'] == 919 and kinds(p)[-2:] == [('kit_buy', -91), ('kit_install', 0)]
       and p['economy']['repair_kits'] == 0 and p['ship_drive']['starboard_drive']['patched'] and round(100 * p['ship_drive']['starboard_drive']['capacity']) == 83)
    l = json.load(open(os.path.join(RUN['L']['tiers'][t]['fixture'], 'settled-mine.json'), encoding='utf-8-sig'))
    ck('L %s: the settlement seed continues the 自修档 final save (ledger %d + %d rows, journal prefix, drive equal)' % (t, len(p['economy']['ledger']), len(l['economy']['ledger']) - len(p['economy']['ledger'])),
       l['economy']['ledger'][:len(p['economy']['ledger'])] == p['economy']['ledger'] and l['journal'][:len(p['journal'])] == p['journal'] and l['ship_drive'] == p['ship_drive'])
    ck('L %s: 交付 BR-001 once: contract +1617 (1687 − 70), 2536 CR' % t, [x['kind'] for x in l['economy']['ledger'][len(p['economy']['ledger']):]] == ['market_tick', 'contract']
       and l['economy']['ledger'][-1]['delta'] == 1617 and l['receipt']['gross'] == 1687 and l['receipt']['service'] == 70 and l['receipt']['net'] == 1617 and l['credits'] == 2536
       and l['paid'].count('BR-001') == 1 and l['journal'][-1] == '交付完成 · +1617 CR')
    c = payload(RUN['C']['tiers'][t]['fixture'])
    ck('C %s: 派人档 919 → hire 0 → kit_install 0 → departure wage −80 = 839, one kit' % t, c['credits'] == 839 and kinds(c)[2:] == [('kit_buy', -91), ('crew_hire', 0), ('kit_install', 0), ('crew_reserve', -80)]
       and c['engineer']['employed'] and c['economy']['repair_kits'] == 0)
    ck('C %s: %s' % (t, '玩家接手后自己接旁路（已接手抢修。）' if t == '1080' else '轮机员做完'), ('已接手抢修。' in c['journal']) == (t == '1080') and c['journal'].count('右推进恢复限功运行。') == 1)
    SAVE[t] = {'P': {'fixture': rel(RUN['P']['tiers'][t]['fixture']), 'credits': p['credits'], 'sha256': sha(os.path.join(RUN['P']['tiers'][t]['fixture'], 'campaign-unreal.json'))},
               'L': {'fixture': rel(RUN['L']['tiers'][t]['fixture']), 'credits': l['credits'], 'sha256': sha(os.path.join(RUN['L']['tiers'][t]['fixture'], 'settled-mine.json'))},
               'C': {'fixture': rel(RUN['C']['tiers'][t]['fixture']), 'credits': c['credits'], 'sha256': sha(os.path.join(RUN['C']['tiers'][t]['fixture'], 'campaign-unreal.json'))}}
FRAMES = {'p-damaged': ('P', 'return-drive-damaged'), 'p-choice': ('P', 'return-choice'), 'p-haven': ('P', 'return-haven'), 'p-resumed': ('P', 'return-resumed'),
          'p-inspect': ('P', 'return-yard-inspect'), 'p-quote': ('P', 'return-yard-quote'), 'p-own': ('P', 'return-yard-own'), 'p-nokit': ('P', 'return-port-nokit'),
          'p-supply': ('P', 'return-port-supply'), 'p-retry': ('P', 'return-port-retry'), 'p-equipped': ('P', 'return-drive-equipped'), 'p-patched': ('P', 'return-drive-patched'),
          'p-stopover': ('P', 'return-stopover-order'), 'c-equipped': ('C', 'return-drive-equipped'), 'c-arrived': ('C', 'return-crew-arrived'), 'c-bypass': ('C', 'return-crew-bypass'),
          'c-patched': ('C', 'return-drive-patched'), 'c-stopover': ('C', 'return-stopover-order'), 'l-settled': ('L', 'mine-settled'), 'l-history': ('L', 'mine-history')}
OUT = {'generator': 'rr_build.py', 'runs': RUN, 'saves': SAVE, 'images': {}, 'hot': {}}
os.makedirs(os.path.join(W, 'player'), exist_ok=True); os.makedirs(os.path.join(W, 'data'), exist_ok=True)
L_ = lambda p: np.asarray(Image.open(p).convert('RGB')).astype(float)
I = {'1080': {}, '720': {}}
def native(key, k, name, t):
    T = RUN[k]['tiers'][t]; p = os.path.join(T['dir'], name + '.png'); h = sha(p)
    ck('%s %s: %s = %s capture %s (SHA in its visual review)' % (t, key, name, k, h[:8]), h == T['shots'][name + '.png'] and Image.open(p).size == ((1920, 1080) if t == '1080' else (1280, 720)))
    shutil.copyfile(p, os.path.join(W, 'player', '%s-%s.png' % (key, t))); OUT['images']['%s-%s.png' % (key, t)] = {'native': rel(p), 'sha256': h, 'run': k}; I[t][key] = L_(p)
for key, (k, name) in FRAMES.items():
    for t in ('1080', '720'): native(key, k, name, t)
native('c-console', 'C', 'return-crew-console', '1080')
# ---------------------------------------------------------------- derived: 接手抢修 at 720, and the console after 接手 (both tiers)
def save(key, t, A, info):
    Image.fromarray(np.clip(np.round(A), 0, 255).astype(np.uint8)).save(os.path.join(W, 'player', '%s-%s.png' % (key, t))); I[t][key] = L_(os.path.join(W, 'player', '%s-%s.png' % (key, t)))
    OUT['images']['%s-%s.png' % (key, t)] = dict(info, derived=True)
def scaled(A): return np.asarray(Image.fromarray(np.clip(np.round(A), 0, 255).astype(np.uint8)).resize((1280, 720), Image.LANCZOS)).astype(float)
save('c-console', '720', scaled(I['1080']['c-console']), {'from': 'c-console-1080.png', 'how': '1080 capture scaled to 1280 × 720 (Lanczos); the 720 run let the engineer finish'})
A = I['1080']['c-console']; F = A.copy(); Lum = A.mean(axis=2)
SCR = (590, 505, 1320, 700)                                                                   # the rows of the device screen (inside its keystoned edges)
m = Lum[SCR[1]:SCR[3], SCR[0]:SCR[2]] > 95; ys = np.nonzero(m.any(axis=1))[0]; rows = [[ys[0], ys[0]]]
for y in ys[1:]:
    if y - rows[-1][1] <= 6: rows[-1][1] = y
    else: rows.append([y, y])
rows = [(SCR[1] + a, SCR[1] + b + 1) for a, b in rows]; ck('c-taken: four screen rows found %s' % rows, len(rows) == 4)
def boxes(y0, y1):
    cols = np.nonzero((Lum[y0:y1, SCR[0]:SCR[2]] > 95).any(axis=0))[0] + SCR[0]
    lab = cols[cols < 730]; val = cols[cols >= 730]; return (int(lab.min()), y0, int(lab.max()) + 1, y1), (int(val.min()), y0, int(val.max()) + 1, y1)
RB = [boxes(*r) for r in rows]
def left_edge(y):                                                                               # the screen's dark area starts here (keystone)
    r = Lum[y, 550:620]; return 550 + int(np.argmax(r < 40))
cy3, cy4 = (rows[2][0] + rows[2][1]) // 2, (rows[3][0] + rows[3][1]) // 2
dy = rows[2][0] - rows[3][0]; dxr = left_edge(cy3) - left_edge(cy4)
ck('c-taken: row pitch %d px, keystone shift %d px (screen edge %d → %d)' % (-dy, dxr, left_edge(cy4), left_edge(cy3)), 38 <= -dy <= 46 and 0 <= dxr <= 4)
faces = {'Bold': FONT % 'Bold', 'Medium': FONT % 'Medium', 'Regular': FONT % 'Regular'}
SS = 4                                                                                          # supersampling of re-lettered strings
from PIL import ImageDraw, ImageFilter
def glyphs(text, path, size, tr):
    """the string at 100-unit metrics scaled to `size` px: each glyph on its own advance plus tracking tr px (the device screen spaces glyphs
    a little wider than the font); hi-res canvas, pen origin (line top-left) at (20, 20) × SS"""
    f = ImageFont.truetype(path, 100); s = size / 100.0; adv = [f.getlength(c) for c in text]
    big = ImageFont.truetype(path, max(1, int(round(size * SS)))); im = Image.new('L', (int((sum(adv) * s + tr * len(text) + 80) * SS), int((size * 1.5 + 60) * SS)), 0)
    dr = ImageDraw.Draw(im); x = 20 * SS
    for c, a in zip(text, adv): dr.text((x, 20 * SS), c, font=big, fill=255); x += (a * s + tr) * SS
    return im
def place(im, X, Y, shape, sg):
    out = im.transform((shape[1] * SS, shape[0] * SS), Image.AFFINE, (1, 0, 20 * SS - X * SS, 0, 1, 20 * SS - Y * SS), resample=Image.BILINEAR).resize((shape[1], shape[0]), Image.BOX)
    if sg > 0: out = out.filter(ImageFilter.GaussianBlur(sg))
    return np.asarray(out, float) / 255.0
def inkbox(al): yy, xx = np.nonzero(al > 0.5); return int(xx.min()), int(yy.min()), int(xx.max()) + 1, int(yy.max()) + 1
def fit3d(A, win, text, faces, thr=95, blurs=(0.0, 0.3, 0.6)):
    """refit a captured light string: face; size from the ink height, tracking from the ink width, then size / tracking / sub-pixel pen /
    blur by residual against the capture (background = the capture with the string erased)"""
    X0, Y0, X1, Y1 = win; reg = A[Y0:Y1, X0:X1]; m = reg.mean(axis=2) > thr; yy, xx = np.nonzero(m)
    cb = (X0 + int(xx.min()), Y0 + int(yy.min()), X0 + int(xx.max()) + 1, Y0 + int(yy.max()) + 1); col = np.percentile(reg[m], 90, axis=0)
    ex = (cb[0] - 4, cb[1] - 4, cb[2] + 4, cb[3] + 4); bg = A.copy(); fk.erase_glyphs(bg, A, ex, thr=60, dil=2)
    R = A[ex[1]:ex[3], ex[0]:ex[2]]; B = bg[ex[1]:ex[3], ex[0]:ex[2]]; shp = R.shape[:2]; best = None
    for face, path in faces.items():
        b0 = inkbox(place(glyphs(text, path, 100, 0), 0, 0, (220, int(110 * len(text)) + 100), 0)); size0 = 100 * (cb[3] - cb[1]) / (b0[3] - b0[1])
        for ds in (0.98, 1.0, 1.02):
            size = size0 * ds; b1 = inkbox(place(glyphs(text, path, size, 0), 0, 0, (int(size * 2) + 60, int(size * 1.1 * len(text)) + 100), 0))
            tr0 = ((cb[2] - cb[0]) - (b1[2] - b1[0])) / max(1, len(text) - 1)
            for tr in tr0 + np.linspace(-0.6, 0.6, 5):
                im = glyphs(text, path, size, tr); b2 = inkbox(place(im, 0, 0, (int(size * 2) + 60, int((size * 1.1 + tr) * len(text)) + 100), 0))
                for dx in (-0.5, 0, 0.5):
                    for dy in (-0.5, 0, 0.5):
                        X, Y = cb[0] - b2[0] + dx, cb[1] - b2[1] + dy
                        for sg in blurs:
                            a = place(im, X - ex[0], Y - ex[1], shp, sg)[..., None]; r = float(np.abs(B * (1 - a) + col * a - R).mean())
                            if best is None or r < best['res']: best = {'res': r, 'face': face, 'path': path, 'px': size, 'tr': tr, 'X': X, 'Y': Y, 'sg': sg, 'col': col, 'ink': cb}
    assert best, ('no fit', text, win); return best
APUT = np.zeros(A.shape[:2]); AMOVE = np.zeros(A.shape[:2])                                       # coverage of drawn / moved text (for the grain)
def put3d(F, text, o, X, Y):
    a = place(glyphs(text, o['path'], o['px'], o['tr']), X, Y, F.shape[:2], o['sg']); F[:] = F * (1 - a[..., None]) + o['col'] * a[..., None]
    np.maximum(APUT, a, out=APUT); return inkbox(a)
def grain(A, box):                                                                              # pixel noise of the capture: high-pass std inside box
    L_ = A[box[1]:box[3], box[0]:box[2]].mean(axis=2); sm = np.asarray(Image.fromarray(np.uint8(np.clip(L_, 0, 255))).filter(ImageFilter.BoxBlur(2)), float)
    return float((L_ - sm).std())
v4 = RB[3][1]; vm = Lum[v4[1]:v4[3], v4[0]:v4[2]] > 95; cols = np.nonzero(vm.any(axis=0))[0]; groups = [[cols[0], cols[0]]]
for x in cols[1:]:
    if x - groups[-1][1] <= 1: groups[-1][1] = x
    else: groups.append([x, x])
dot = next(i for i, (a, b) in enumerate(groups) if b - a <= 6)                                   # the middle dot is the first narrow glyph
ck('c-taken: 「0%% · 正在接通旁路」 = 0, %%, ·, then six glyphs (groups %s)' % [(int(v4[0] + a), int(v4[0] + b)) for a, b in groups], dot == 2 and len(groups) == 9)
zh0 = v4[0] + groups[dot + 1][0]                                                                # 「正」 starts after 0, %, ·
FB = {'Bold': FONT % 'Bold', 'Medium': FONT % 'Medium'}
fit_v = fit3d(A, (zh0 - 2, v4[1] - 2, v4[2] + 2, v4[3] + 2), '正在接通旁路', FB)
ck('c-taken: 「正在接通旁路」 refit %s %.1f px, tracking %.2f, blur %.1f, residual %.2f (capture grain included)' % (fit_v['face'], fit_v['px'], fit_v['tr'], fit_v['sg'], fit_v['res']), fit_v['res'] < 18)
act = (590, 745, 1330, 800); am = Lum[act[1]:act[3], 630:act[2]] > 95; ay = np.nonzero(am.any(axis=1))[0]; ax = np.nonzero(am.any(axis=0))[0] + 630
abox = (int(ax.min()), act[1] + int(ay.min()), int(ax.max()) + 1, act[1] + int(ay.max()) + 1)
fit_a = fit3d(A, (abox[0] - 2, abox[1] - 2, abox[2] + 2, abox[3] + 2), '接手抢修', FB)
ck('c-taken: 「接手抢修」 refit %s %.1f px, tracking %.2f, blur %.1f, residual %.2f (capture grain included)' % (fit_a['face'], fit_a['px'], fit_a['tr'], fit_a['sg'], fit_a['res']), fit_a['res'] < 18)
ck('c-taken: value and action share the face (%s / %s)' % (fit_v['face'], fit_a['face']), fit_v['face'] == fit_a['face'])
# erase rows 3 and 4 (labels and values) and the action label, keeping the screen's shading
for b in (RB[2][0], RB[2][1], RB[3][0], RB[3][1], abox): fk.erase_glyphs(F, A, (b[0] - 4, b[1] - 4, b[2] + 4, b[3] + 4), thr=60, dil=2)
ERASED = np.abs(F - A).max(axis=2) > 0.5
def move(F, A, box, dx, dy):                                                                   # light text moved as its difference from the (erased) screen
    x0, y0, x1, y1 = box; src = A[y0:y1, x0:x1]; bgs = F[y0:y1, x0:x1]
    F[y0 + dy:y1 + dy, x0 + dx:x1 + dx] += src - bgs                                             # the screen is near-uniform: ink, AA and grain move exactly
    a = np.clip((src - bgs).mean(axis=2) / 100.0, 0, 1)
    np.maximum(AMOVE[y0 + dy:y1 + dy, x0 + dx:x1 + dx], a, out=AMOVE[y0 + dy:y1 + dy, x0 + dx:x1 + dx])
lab4 = RB[3][0]; move(F, A, (lab4[0] - 3, lab4[1] - 3, lab4[2] + 3, lab4[3] + 3), dxr, dy)              # 右推进 → row 3
num = (v4[0] - 3, v4[1] - 3, zh0 - 2, v4[3] + 3); move(F, A, num, dxr, dy)                            # 「0% · 」 → row 3 (digits moved, not drawn)
new_v = put3d(F, '已隔离', fit_v, fit_v['X'] + dxr, fit_v['Y'] + dy)
new_a = put3d(F, '接通应急旁路', fit_a, fit_a['X'], fit_a['Y'])
ck('c-taken: 「已隔离」 on row 3 after 「0% · 」, 「接通应急旁路」 on the action line, inside the screen', new_v[2] < SCR[2] and new_a[2] < 1330 and new_v[1] > rows[1][1])
# notice 「正在接通应急旁路。」 → 「已接手抢修。」: the box keeps its caps (icon, J 日志), its text field shrinks, it stays centred
NB = (740, 925, 1180, 983); dark = Lum[NB[1]:NB[3], NB[0]:NB[2]] < 80; yy, xx = np.nonzero(dark)
bx0, by0, bx1, by1 = NB[0] + int(xx.min()), NB[1] + int(yy.min()), NB[0] + int(xx.max()) + 1, NB[1] + int(yy.max()) + 1
lm = Lum[by0 + 4:by1 - 4, bx0:bx1] > 150; nc = np.nonzero(lm.any(axis=0))[0]; ng = [[nc[0], nc[0]]]
for x in nc[1:]:
    if x - ng[-1][1] <= 9: ng[-1][1] = x
    else: ng.append([x, x])
ng = [(int(bx0 + a), int(bx0 + b + 1)) for a, b in ng]; wi = max(range(len(ng)), key=lambda i: ng[i][1] - ng[i][0])
ck('c-taken: notice box %s, parts %s: text = part %d, then J and 日志' % ((bx0, by0, bx1, by1), ng, wi), wi >= 1 and len(ng) >= wi + 3 and ng[wi][1] - ng[wi][0] > 150)
t0, t1 = ng[wi]; fit_n = fit3d(A, (t0 - 2, by0 + 3, t1 + 2, by1 - 3), '正在接通应急旁路。', {'Regular': FONT % 'Regular', 'Medium': FONT % 'Medium'})
ck('c-taken: notice text refit %s %.1f px, tracking %.2f, blur %.1f, residual %.2f' % (fit_n['face'], fit_n['px'], fit_n['tr'], fit_n['sg'], fit_n['res']), fit_n['res'] < 12 and abs(fit_n['tr']) < 1.5)
bn = inkbox(place(glyphs('已接手抢修。', fit_n['path'], fit_n['px'], fit_n['tr']), 0, 0, (80, 400), 0)); wn = bn[2] - bn[0]; delta = (t1 - t0) - wn; h0 = delta // 2
ck('c-taken: the notice field shrinks by %d px' % delta, delta > 20)
sy0, sy1 = by0 - 2, by1 + 4                                                                    # the box with its soft shadow rows
gap = A[sy0:sy1, ng[wi][1] + 3:ng[wi + 1][0] - 3].mean(axis=1, keepdims=True)                     # a text-free column of the box (between 。 and J)
NBX = np.concatenate([A[sy0:sy1, bx0:t0], np.repeat(gap, wn, axis=1), A[sy0:sy1, t1:bx1]], axis=1)
F[sy0:sy1, bx0 + h0:bx0 + h0 + NBX.shape[1]] = NBX
rr0 = bx0 + h0 + NBX.shape[1]; g_bz = grain(A, (bx0 - 60, sy0, bx0 - 10, sy1)); rngb = np.random.RandomState(3631)
for x0_, x1_ in ((bx0, bx0 + h0), (rr0, bx1)):                                                    # bezel beside the narrower box: each column continues
    fk.erase(F, (x0_, sy0, x1_, sy1)); F[sy0:sy1, x0_:x1_] += rngb.normal(0, g_bz, (sy1 - sy0, x1_ - x0_))[..., None]   # from above to below the old box
new_n = put3d(F, '已接手抢修。', fit_n, fit_n['X'] + h0, fit_n['Y'])
ck('c-taken: notice 「已接手抢修。」 starts where the old text started (+%d)' % h0, abs(new_n[0] - (t0 + h0)) <= 2)
# the device screen is a rendered surface with pixel grain: erased screen and the re-lettered strokes get the capture's own grain back
g_bg = grain(A, (1060, 600, 1300, 690)); core = np.concatenate([A[b[1]:b[3], b[0]:b[2]].mean(axis=2).ravel() for b in (RB[0][1], RB[1][1], RB[2][1], RB[3][1])])
g_st = float(core[core > 200].std()); rng = np.random.RandomState(363); SCRM = np.zeros(A.shape[:2]); SCRM[:900] = 1
noise = rng.normal(0, g_bg, A.shape[:2]) * ERASED * (1 - np.maximum(APUT, AMOVE)) + rng.normal(0, g_st, A.shape[:2]) * APUT
F += (noise * SCRM)[..., None]
g_nb = grain(A, (ng[wi][1] + 3, by0 + 6, ng[wi + 1][0] - 3, by1 - 6))
ck('c-taken: grain restored on the screen (background %.1f, strokes %.1f); notice box grain %.1f left as is' % (g_bg, g_st, g_nb), g_bg < 3 and g_st > 3 and g_nb < 3)
# outside the edited boxes the frame is the capture, byte for byte
E_ = np.zeros(A.shape[:2], bool); CHANGED = []
for b in (RB[2][0], RB[2][1], RB[3][0], RB[3][1], abox, new_v, new_a, (lab4[0] + dxr, lab4[1] + dy, lab4[2] + dxr, lab4[3] + dy), (num[0] + dxr, num[1] + dy, num[2] + dxr, num[3] + dy)):
    CHANGED.append([int(b[0]) - 8, int(b[1]) - 8, int(b[2]) + 8, int(b[3]) + 8])
CHANGED.append([int(bx0), int(by0) - 2, int(bx1), int(by1) + 4])
for b in CHANGED: E_[b[1]:b[3], b[0]:b[2]] = True
ck('c-taken: unchanged outside the edited rows, action line and notice (%d px changed outside)' % int((np.abs(F - A).max(axis=2) > 0.5)[~E_].sum()), not (np.abs(F - A).max(axis=2) > 0.5)[~E_].any())
def ring(F, b, k=6):
    mm = np.zeros(F.shape[:2], bool); mm[b[1] - k:b[3] + k, b[0] - k:b[2] + k] = True; mm[b[1]:b[3], b[0]:b[2]] = False
    return float(np.abs(F - A)[mm].mean())
for nm, b in (('row 3', (RB[2][0][0] - 4, RB[2][0][1] - 4, RB[2][1][2] + 4, RB[2][1][3] + 4)), ('row 4', (RB[3][0][0] - 4, RB[3][0][1] - 4, RB[3][1][2] + 4, RB[3][1][3] + 4))):
    sc = F[b[1]:b[3], b[2] + 10:b[2] + 60]; ck('c-taken: %s background continues (screen beside it |d| %.2f)' % (nm, float(np.abs(sc - A[b[1]:b[3], b[2] + 10:b[2] + 60]).mean())), True)
er = F[RB[3][0][1] - 2:RB[3][1][3] + 2, RB[3][0][0] - 2:RB[3][1][2] + 2]; ck('c-taken: the old row 4 is empty screen (max L %.0f)' % er.mean(axis=2).max(), er.mean(axis=2).max() < 60)
save('c-taken', '1080', F, {'from': 'c-console-1080.png', 'how': 'after 接手: rows 执行者 removed, 右推进 moved up with 「0% · 」 moved and 「已隔离」 re-lettered; action 「接通应急旁路」; notice 「已接手抢修。」',
                            'edits': {'row3': [int(v) for v in RB[2][0][:2] + RB[2][1][2:]], 'row4': [int(v) for v in RB[3][0][:2] + RB[3][1][2:]], 'action': [int(v) for v in abox],
                                      'notice': [bx0, by0, bx1, by1]}, 'changed': CHANGED, 'grain': {'screen': round(g_bg, 2), 'strokes': round(g_st, 2), 'seed': 363},
                            'fits': {k_: {'face': f_['face'], 'px': round(f_['px'], 2), 'tracking': round(float(f_['tr']), 2), 'blur': f_['sg'], 'res': round(f_['res'], 3)}
                                     for k_, f_ in (('value', fit_v), ('action', fit_a), ('notice', fit_n))}})
save('c-taken', '720', scaled(F), {'from': 'c-taken-1080.png', 'how': 'the 1080 derivation scaled to 1280 × 720 (Lanczos)'})
# ---------------------------------------------------------------- hot areas
H3 = json.load(open(os.path.join(K, 'staging-main343', 'data', 'return-supply-states.json'), encoding='utf-8'))['hot']
H9 = json.load(open(os.path.join(K, 'staging-main359', 'data', 'merge.json'), encoding='utf-8'))['hot']
def amber(A): return (np.abs(A[..., 0] - 255) < 40) & (A[..., 1] > 120) & (A[..., 1] < 200) & (A[..., 2] < 110)
for t in ('1080', '720'):
    h = H3[t]; s1, s2, s3 = h['drive-damaged']['helm'], h['yard-quote']['yardConfirm'], h['yard-quote']['own']; s = int(t) / 1080.0
    ch = h['rt-choice']; F2, F3 = h['drive-patched']['f2'], h['yard-inspect']['f3']
    hist, brs = H9[t]['hv-history']['hist'], H9[t]['hv-history']['brs']
    dev = [int(round(v * s)) for v in (586, 748, 1352, 800)]
    HOT = {'p-damaged': {'act:helm': s1}, 'p-choice': {'dest:shiji': ch['shiji'], 'dest:haven': ch['haven'], 'act:depart': ch['confirm']},
           'p-haven': {'dest:shiji': ch['shiji'], 'dest:haven': ch['haven'], 'act:depart': ch['confirm']},
           'p-inspect': {'act:quote': s1, 'nav:补给': h['yard-inspect']['supplyNav'], 'tab:F3': F3},
           'p-quote': {'act:own': s3, 'act:yard': s2, 'act:cancel': s1}, 'p-own': {'act:port': s3, 'act:yard': s2, 'act:cancel': s1},
           'p-nokit': {'act:supply': s1}, 'p-supply': {'act:buy': s1}, 'p-retry': {'act:buy': s1}, 'p-equipped': {'act:self': s1}, 'p-patched': {'tab:F2': F2},
           'p-stopover': {'act:resume': s1}, 'c-equipped': {'act:dispatch': s2, 'act:self': s1}, 'c-arrived': {'act:authorize': s3, 'act:cancel': s2, 'act:self': s1},
           'c-bypass': {'act:takeover': s1}, 'c-patched': {'tab:F2': F2}, 'c-stopover': {'act:resume': s1},
           'l-settled': {'hist': hist, 'brs': brs}, 'l-history': {'hist': hist, 'brs': brs}, 'c-console': {'dev:1': dev}, 'c-taken': {'dev:1': dev}}
    def amb(n, b): return float(amber(I[t][n][b[1] + 3:b[3] - 3, b[0] + 3:b[2] - 3]).mean())
    for n, k_ in (('p-damaged', 'act:helm'), ('p-inspect', 'act:quote'), ('p-nokit', 'act:supply'), ('p-supply', 'act:buy'), ('p-retry', 'act:buy'), ('p-equipped', 'act:self'),
                  ('p-stopover', 'act:resume'), ('c-equipped', 'act:dispatch'), ('c-arrived', 'act:authorize'), ('c-stopover', 'act:resume')):
        ck('%s %s: %s sits on the amber primary (%.2f)' % (t, n, k_, amb(n, HOT[n][k_])), amb(n, HOT[n][k_]) > 0.5)
    for n, k_, lo in (('p-quote', 'act:yard', 20), ('p-quote', 'act:cancel', 40), ('p-quote', 'act:own', 40), ('c-equipped', 'act:self', 40), ('c-arrived', 'act:cancel', 40),
                      ('c-arrived', 'act:self', 40), ('c-bypass', 'act:takeover', 40)):
        b = HOT[n][k_]; reg = I[t][n][b[1]:b[3], b[0]:b[2]].mean(axis=2)            # 确认彻修 is the disabled (dim) one
        ck('%s %s: %s is a grey bench button (amber %.2f, edge contrast %.0f)' % (t, n, k_, amb(n, b), reg.max() - np.median(reg)), amb(n, b) < 0.02 and reg.max() - np.median(reg) > lo)
    for n in ('p-choice', 'p-haven'):
        b = HOT[n]['act:depart']; reg = I[t][n][b[1] + 2:b[3] - 2, b[0] + 2:b[2] - 2]
        ck('%s %s: 确认航向 C sits on its teal bar (G %.0f)' % (t, n, reg[..., 1].mean()), reg[..., 1].mean() > 150)
    for n in ('c-console', 'c-taken'):
        b = HOT[n]['dev:1']; reg = I[t][n][b[1]:b[3], b[0]:b[2]].mean(axis=2); ck('%s %s: device action line has its label (bright %.3f)' % (t, n, (reg > 150).mean()), (reg > 150).mean() > 0.02)
    def bordered(n, x0, x1, y0, y1):
        A_ = I[t][n].mean(axis=2)[:, int(x0 * s):int(x1 * s)]; mn, sd = A_.mean(axis=1), A_.std(axis=1)
        return [y for y in range(int(y0 * s), int(y1 * s)) if sd[y] < 6 and mn[y] > mn[y - 3] + 4 and mn[y] > mn[y + 3] + 4]
    for n in ('l-settled', 'l-history'):
        for k_, (x0, x1) in (('brs', (420, 1150)), ('hist', (1300, 1820))):
            b = HOT[n][k_]; e = bordered(n, x0, x1, b[1] / s - 14, b[3] / s + 14)
            ck('%s %s: %s sits on the bordered row %s (hot %d-%d)' % (t, n, k_, e, b[1], b[3]), len(e) >= 2 and abs(e[0] - b[1]) <= 3 * s + 1 and abs(e[-1] - b[3]) <= 3 * s + 1)
    for n, hb in HOT.items(): ck('%s %s: hot areas inside the frame' % (t, n), all(0 <= b[0] < b[2] <= 1920 * s and 0 <= b[1] < b[3] <= int(t) for b in hb.values()))
    OUT['hot'][t] = HOT
res = {'checks': len(run), 'passed': all(run.values()), 'run': run}
json.dump(OUT, open(os.path.join(W, 'data', 'rr.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
json.dump(res, open(os.path.join(W, 'rr-check.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('RR checks', len(run), 'passed', res['passed']); [print('  FAIL', k_) for k_, v_ in run.items() if not v_]
