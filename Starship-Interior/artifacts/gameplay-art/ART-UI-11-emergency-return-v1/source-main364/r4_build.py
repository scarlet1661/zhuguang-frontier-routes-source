# ART-UI-11 MAIN364 (Claude): frames of the session with the 派人档 branch completed on the MAIN364 Shipping originals.
# Main line (自修档 → 结算档, one save, 2536): the staging-main363 frames by path (../staging-main363/player/…, SHA = its SHA256SUMS).
# 派人档 (MAIN364 program 37285e9b…, Drive364/main364-originals-for-claude.json b2031d8e…, values main364-values-for-claude.json 6ef35cc0…):
#   720 run = the engineer finishes, 1080 run = the player takes over; both end at 石脊 with 委托净收 1617, 维修支出 91, 船员支出 80, 已实现 1446,
#   余额 2456 (crew_reserve −80 at departure counted once; crew_paid at arrival is 0 cash and not counted again).
#   Natives (byte copies, SHA = index): 柜内 1 件 / 已到诊断台 / 正在接通旁路 / 临修后 / 在途委托 / 账本 / 历史流水, both tiers; 接手抢修 console 1080.
#   Derived (no digit drawn): c-console 720 = the 1080 接手抢修 capture scaled; c-taken = that capture after 接手 (WayfarerSession.cpp:248, phase
#   back to 已隔离; WayfarerInterface226.cpp:83, no 执行者 row): 执行者 row removed, 右推进 row moved up with 「0% · 」 moved from the capture,
#   「已隔离」 / 「接通应急旁路」 / notice 「已接手抢修。」 re-lettered on fitted faces (the notice box keeps its width), grain restored; 720 scaled.
# Usage: python r4_build.py <游戏 root> <work dir> <ART-UI-11 dir>
import sys, os, json, hashlib, shutil
import numpy as np
from PIL import Image, ImageFont, ImageDraw, ImageFilter
ROOT, W, K = sys.argv[1:4]
SRC = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, SRC); import fitkit as fk
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
rel = lambda p: os.path.relpath(p, ROOT).replace('\\', '/')
UL = os.path.join(ROOT, 'Starship-Unreal-Lab'); EV = os.path.join(UL, 'Automation', 'Evidence'); D4 = os.path.join(EV, 'Drive364')
FONT = os.path.join(ROOT, 'Starship-Interior', 'artifacts', 'freight-art-v132', 'fonts', 'HarmonyOS_Sans_SC', 'HarmonyOS_Sans_SC_%s.ttf')
run = {}
def ck(k, v): run[k] = bool(v)
OUT = {'generator': 'r4_build.py', 'images': {}, 'hot': {'720': {}, '1080': {}}}
os.makedirs(os.path.join(W, 'player'), exist_ok=True); os.makedirs(os.path.join(W, 'data'), exist_ok=True)
L_ = lambda p: np.asarray(Image.open(p).convert('RGB')).astype(float)
I = {'1080': {}, '720': {}}
# ---------------------------------------------------------------- main line: staging-main363 by path
P3 = os.path.join(K, 'staging-main363'); SUMS3 = {l[66:]: l[:64] for l in open(os.path.join(P3, 'SHA256SUMS.txt'), encoding='utf-8').read().splitlines()}
ck('staging-main363 frozen (SHA256SUMS 7ccbf2bf…)', sha(os.path.join(P3, 'SHA256SUMS.txt')) == '7ccbf2bf5c457e792c101ba7a1a21dafc640469fc0bf35340c6d78c8d202abd0')
X3 = json.load(open(os.path.join(P3, 'data', 'rr.json'), encoding='utf-8'))
for f, m in X3['images'].items():
    key, t = f[:-4].rsplit('-', 1)
    if not key.startswith(('p-', 'l-')): continue
    ok = sha(os.path.join(P3, 'player', f)) == SUMS3['player/' + f] == m['sha256']
    ck('%s %s: staging-main363 frame by path, SHA = its SHA256SUMS = its capture' % (t, key), ok)
    OUT['images'][f] = {'ref': '../staging-main363/player/' + f, 'sha256': m['sha256'], 'native': m['native'], 'run': m['run']}
    OUT['hot'][t][key] = X3['hot'][t].get(key, {}); I[t][key] = L_(os.path.join(P3, 'player', f))
OUT['main363'] = {'package': 'staging-main363', 'sha256sums': sha(os.path.join(P3, 'SHA256SUMS.txt')), 'saves': X3['saves'], 'runs': {k: X3['runs'][k] for k in ('P', 'L')}}
# ---------------------------------------------------------------- 派人档: MAIN364 originals, values, saves
IDXP = os.path.join(D4, 'main364-originals-for-claude.json'); IDX = json.load(open(IDXP, encoding='utf-8'))
VALP = os.path.join(D4, 'main364-values-for-claude.json'); VAL = json.load(open(VALP, encoding='utf-8'))
REVP = os.path.join(UL, 'Docs', 'ArtContracts', 'ART-UI-11-drive-main364-review.json'); REV = json.load(open(REVP, encoding='utf-8'))
EXE = '37285e9b5a4e48820a3d17a221e5453594cb5eb9f033a61de6e9f1e5128c513a'
ck('MAIN364 originals index b2031d8e… (30, version 364, raw captures) and values 6ef35cc0… as the receipt names them',
   sha(IDXP) == REV['authorOriginals']['sha256'] == 'b2031d8eb9e9f5be8f1f7ae7118217db176e312da772dda1e3fd5841935f25a3' and len(IDX['images']) == 30 and IDX['version'] == 364
   and IDX['unchangedRawCaptures'] and IDX['executableSha256'] == EXE == REV['executableSha256'] and sha(VALP) == REV['authorValues']['sha256'])
OUT['index'] = {'path': rel(IDXP), 'sha256': sha(IDXP)}; OUT['values'] = {'path': rel(VALP), 'sha256': sha(VALP)}; OUT['receipt'] = {'path': rel(REVP), 'sha256': sha(REVP)}
br = VAL['branches']; pc, cc = br['player']['summary']['completed'], br['crewTakeover']['summary']['completed']
ck('values: 自修 2536 / 已实现 1526 / 船员支出 0; 派人 2456 / 已实现 1446 / 船员支出 80; both 委托净收 1617, 维修支出 91, one kit bought and installed',
   (pc['closing'], pc['realized'], pc['crewCost'], pc['maintenance']) == (2536, 1526, 0, 91) and (cc['closing'], cc['realized'], cc['cashDelta'], cc['crewCost'], cc['maintenance']) == (2456, 1446, 1446, 80, 91)
   and pc['freightNet'] == cc['freightNet'] == 1617 and all(br[b][k] == 1 for b in ('player', 'crewTakeover') for k in ('kitPurchases', 'kitInstalls', 'contractReceipts')))
ck('values rule: crewCost reads only crew_reserve; crew_paid is not a second expense', any('crew_paid is not a second expense' in r for r in VAL['rules']))
SAVE = {}
for t, mode, path in (('720', 'crewdrive720', 'robot completes'), ('1080', 'crewdrive1080', 'player takes over robot repair')):
    j = json.load(open(os.path.join(D4, 'normal', mode + '.json'), encoding='utf-8')); sp = VAL['shipping'][mode]
    ck('%s: run passed on the MAIN364 exe, no personal save; the shipped ledger is %s with 2456 / 船员支出 80' % (t, path), j['passed'] and j['sha256'] == EXE and not j['personalSaveAccessed']
       and sp['repairPath'] == path and sp['ledger']['credits'] == 2456 and sp['ledger']['completed']['crewCost'] == 80)
    d = json.loads(open(os.path.join(j['fixture'], 'campaign-unreal.json'), 'rb').read().decode('utf-8-sig')); s = json.loads(d['payload'])
    kinds = [(x['kind'], x.get('delta')) for x in s['economy']['ledger'] if not x['kind'].endswith(('_tick', '_open'))]
    ck('%s: final save 2456 - kit_buy −91, crew_hire 0, kit_install 0, crew_reserve −80, crew_paid 0, contract +1617 once' % t, s['credits'] == 2456 and
       kinds[2:] == [('kit_buy', -91), ('crew_hire', 0), ('kit_install', 0), ('crew_reserve', -80), ('crew_paid', 0), ('contract', 1617)] and s['paid'].count('BR-001') == 1)
    ck('%s: %s' % (t, '玩家接手（已接手抢修。）' if t == '1080' else '轮机员做完（无接手）'), ('已接手抢修。' in s['journal']) == (t == '1080') and s['journal'].count('右推进恢复限功运行。') == 1)
    SAVE[t] = {'fixture': rel(j['fixture']), 'sha256': sha(os.path.join(j['fixture'], 'campaign-unreal.json')), 'credits': s['credits'], 'path': path}
OUT['crewSaves'] = SAVE
CMAP = {'c-equipped': 'return-drive-equipped.png', 'c-arrived': 'return-crew-arrived.png', 'c-bypass': 'return-crew-bypass.png', 'c-patched': 'return-drive-patched.png',
        'c-stopover': 'return-stopover-order.png', 'c-ledger': 'return-crew-ledger.png', 'c-history': 'return-crew-history.png'}
BYMODE = {(i['mode'], i['file']): i for i in IDX['images']}
def native(key, t, name):
    i = BYMODE[('crewdrive' + t, name)]; p = i['path']; h = sha(p)
    ck('%s %s: %s = MAIN364 original %s (SHA in the index)' % (t, key, name, h[:8]), h == i['sha256'] and Image.open(p).size == ((1920, 1080) if t == '1080' else (1280, 720)))
    shutil.copyfile(p, os.path.join(W, 'player', '%s-%s.png' % (key, t))); I[t][key] = L_(p)
    OUT['images']['%s-%s.png' % (key, t)] = {'native': rel(p), 'sha256': h, 'run': 'C4', 'scenario': i['scenario']}
for key, name in CMAP.items():
    for t in ('1080', '720'): native(key, t, name)
native('c-console', '1080', 'return-crew-console.png')
OUT['unused'] = {'720 return-crew-console.png': {'sha256': BYMODE[('crewdrive720', 'return-crew-console.png')]['sha256'], 'why': '轮机员完工后的诊断台（限功运行，无可执行操作），不是决定帧'},
                 'early frames': '两档的受损 / 去向框 / 船坞 / 续航与主线同一时刻，主线沿用 staging-main363'}
# ---------------------------------------------------------------- derived
def save(key, t, A, info):
    Image.fromarray(np.clip(np.round(A), 0, 255).astype(np.uint8)).save(os.path.join(W, 'player', '%s-%s.png' % (key, t))); I[t][key] = L_(os.path.join(W, 'player', '%s-%s.png' % (key, t)))
    OUT['images']['%s-%s.png' % (key, t)] = dict(info, derived=True)
def scaled(A): return np.asarray(Image.fromarray(np.clip(np.round(A), 0, 255).astype(np.uint8)).resize((1280, 720), Image.LANCZOS)).astype(float)
save('c-console', '720', scaled(I['1080']['c-console']), {'from': 'c-console-1080.png', 'how': 'the MAIN364 1080 接手抢修 capture scaled to 1280 × 720 (Lanczos); the 720 run let the engineer finish'})
SS = 4
def glyphs(text, path, size, tr):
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
def grain(A, box):
    L0 = A[box[1]:box[3], box[0]:box[2]].mean(axis=2); sm = np.asarray(Image.fromarray(np.uint8(np.clip(L0, 0, 255))).filter(ImageFilter.BoxBlur(2)), float)
    return float((L0 - sm).std())
A = I['1080']['c-console']; F = A.copy(); Lum = A.mean(axis=2)
APUT = np.zeros(A.shape[:2]); AMOVE = np.zeros(A.shape[:2])
def put3d(F, text, o, X, Y):
    a = place(glyphs(text, o['path'], o['px'], o['tr']), X, Y, F.shape[:2], o['sg']); F[:] = F * (1 - a[..., None]) + o['col'] * a[..., None]
    np.maximum(APUT, a, out=APUT); return inkbox(a)
def move(F, A, box, dx, dy):
    x0, y0, x1, y1 = box; src = A[y0:y1, x0:x1]; bgs = F[y0:y1, x0:x1]; F[y0 + dy:y1 + dy, x0 + dx:x1 + dx] += src - bgs
    a = np.clip((src - bgs).mean(axis=2) / 100.0, 0, 1); np.maximum(AMOVE[y0 + dy:y1 + dy, x0 + dx:x1 + dx], a, out=AMOVE[y0 + dy:y1 + dy, x0 + dx:x1 + dx])
SCR = (612, 528, 1300, 705); SPLIT = 740                                                    # this capture's screen rows (inside its edges), label / value split
m = Lum[SCR[1]:SCR[3], SCR[0]:SCR[2]] > 95; ys = np.nonzero(m.any(axis=1))[0]; rows = [[ys[0], ys[0]]]
for y in ys[1:]:
    if y - rows[-1][1] <= 6: rows[-1][1] = y
    else: rows.append([y, y])
rows = [(SCR[1] + a, SCR[1] + b + 1) for a, b in rows]; ck('c-taken: four screen rows %s' % rows, len(rows) == 4)
def boxes(y0, y1):
    cols = np.nonzero((Lum[y0:y1, SCR[0]:SCR[2]] > 95).any(axis=0))[0] + SCR[0]; lab = cols[cols < SPLIT]; val = cols[cols >= SPLIT]
    return (int(lab.min()), y0, int(lab.max()) + 1, y1), (int(val.min()), y0, int(val.max()) + 1, y1)
RB = [boxes(*r) for r in rows]
def left_edge(y): r = Lum[y, 560:660]; return 560 + int(np.argmax(r < 40))
cy3, cy4 = (rows[2][0] + rows[2][1]) // 2, (rows[3][0] + rows[3][1]) // 2
dy = rows[2][0] - rows[3][0]; dxr = left_edge(cy3) - left_edge(cy4)
ck('c-taken: row pitch %d px, keystone shift %d px (screen edge %d → %d), labels shift %d' % (-dy, dxr, left_edge(cy4), left_edge(cy3), RB[2][0][0] - RB[3][0][0]),
   34 <= -dy <= 46 and 0 <= dxr <= 5 and abs((RB[2][0][0] - RB[3][0][0]) - dxr) <= 2)
v4 = RB[3][1]; vm = Lum[v4[1]:v4[3], v4[0]:v4[2]] > 95; cols = np.nonzero(vm.any(axis=0))[0]; groups = [[cols[0], cols[0]]]
for x in cols[1:]:
    if x - groups[-1][1] <= 1: groups[-1][1] = x
    else: groups.append([x, x])
dot = next(i for i, (a, b) in enumerate(groups) if b - a <= 6)
ck('c-taken: 「0%% · 正在接通旁路」 = 0, %%, ·, then six glyphs (groups %s)' % [(int(v4[0] + a), int(v4[0] + b)) for a, b in groups], dot == 2 and len(groups) == 9)
zh0 = v4[0] + groups[dot + 1][0]
FB = {'Bold': FONT % 'Bold', 'Medium': FONT % 'Medium'}
fit_v = fit3d(A, (zh0 - 2, v4[1] - 2, v4[2] + 2, v4[3] + 2), '正在接通旁路', FB)
ck('c-taken: 「正在接通旁路」 refit %s %.1f px, tracking %.2f, blur %.1f, residual %.2f (capture grain included)' % (fit_v['face'], fit_v['px'], fit_v['tr'], fit_v['sg'], fit_v['res']), fit_v['res'] < 18)
act = (600, 750, 1320, 805); am = Lum[act[1]:act[3], 650:act[2]] > 95; ay = np.nonzero(am.any(axis=1))[0]; ax = np.nonzero(am.any(axis=0))[0] + 650
abox = (int(ax.min()), act[1] + int(ay.min()), int(ax.max()) + 1, act[1] + int(ay.max()) + 1)
fit_a = fit3d(A, (abox[0] - 2, abox[1] - 2, abox[2] + 2, abox[3] + 2), '接手抢修', FB)
ck('c-taken: 「接手抢修」 refit %s %.1f px, tracking %.2f, blur %.1f, residual %.2f (capture grain included)' % (fit_a['face'], fit_a['px'], fit_a['tr'], fit_a['sg'], fit_a['res']), fit_a['res'] < 18)
ck('c-taken: value and action share the face (%s / %s)' % (fit_v['face'], fit_a['face']), fit_v['face'] == fit_a['face'])
for b in (RB[2][0], RB[2][1], RB[3][0], RB[3][1], abox): fk.erase_glyphs(F, A, (b[0] - 4, b[1] - 4, b[2] + 4, b[3] + 4), thr=60, dil=2)
ERASED = np.abs(F - A).max(axis=2) > 0.5
lab4 = RB[3][0]; move(F, A, (lab4[0] - 3, lab4[1] - 3, lab4[2] + 3, lab4[3] + 3), dxr, dy)
num = (v4[0] - 3, v4[1] - 3, zh0 - 2, v4[3] + 3); move(F, A, num, dxr, dy)
new_v = put3d(F, '已隔离', fit_v, fit_v['X'] + dxr, fit_v['Y'] + dy)
new_a = put3d(F, '接通应急旁路', fit_a, fit_a['X'], fit_a['Y'])
ck('c-taken: 「已隔离」 on row 3 after 「0% · 」, 「接通应急旁路」 on the action line, inside the screen', new_v[2] < SCR[2] and new_a[2] < 1310 and new_v[1] > rows[1][1])
# notice: this program's box has a fixed width (text left, J 日志 right) - only its text changes
NB = (700, 925, 1230, 983); dark = Lum[NB[1]:NB[3], NB[0]:NB[2]] < 80; yy, xx = np.nonzero(dark)
bx0, by0, bx1, by1 = NB[0] + int(xx.min()), NB[1] + int(yy.min()), NB[0] + int(xx.max()) + 1, NB[1] + int(yy.max()) + 1
lm = Lum[by0 + 4:by1 - 4, bx0:bx1] > 150; nc = np.nonzero(lm.any(axis=0))[0]; ng = [[nc[0], nc[0]]]
for x in nc[1:]:
    if x - ng[-1][1] <= 9: ng[-1][1] = x
    else: ng.append([x, x])
ng = [(int(bx0 + a), int(bx0 + b + 1)) for a, b in ng]; wi = max(range(len(ng)), key=lambda i: ng[i][1] - ng[i][0])
ck('c-taken: notice box %s, parts %s: text = part %d, J 日志 apart at the right' % ((bx0, by0, bx1, by1), ng, wi), wi >= 1 and len(ng) >= wi + 3 and ng[wi + 1][0] - ng[wi][1] > 40)
t0, t1 = ng[wi]; fit_n = fit3d(A, (t0 - 2, by0 + 3, t1 + 2, by1 - 3), '正在接通应急旁路。', {'Regular': FONT % 'Regular', 'Medium': FONT % 'Medium'})
ck('c-taken: notice text refit %s %.1f px, tracking %.2f, blur %.1f, residual %.2f' % (fit_n['face'], fit_n['px'], fit_n['tr'], fit_n['sg'], fit_n['res']), fit_n['res'] < 12 and abs(fit_n['tr']) < 1.5)
fk.erase_glyphs(F, A, (t0 - 3, by0 + 3, t1 + 3, by1 - 3), thr=120, dil=2)
new_n = put3d(F, '已接手抢修。', fit_n, fit_n['X'], fit_n['Y'])
ck('c-taken: notice 「已接手抢修。」 starts where the old text started, box and J 日志 untouched', abs(new_n[0] - t0) <= 2 and new_n[2] < ng[wi + 1][0] - 20)
g_bg = grain(A, (1060, 600, 1290, 700)); core = np.concatenate([A[b[1]:b[3], b[0]:b[2]].mean(axis=2).ravel() for b in (RB[0][1], RB[1][1], RB[2][1], RB[3][1])])
g_st = float(core[core > 200].std()); rng = np.random.RandomState(364); SCRM = np.zeros(A.shape[:2]); SCRM[:900] = 1
F += ((rng.normal(0, g_bg, A.shape[:2]) * ERASED * (1 - np.maximum(APUT, AMOVE)) + rng.normal(0, g_st, A.shape[:2]) * APUT) * SCRM)[..., None]
g_nb = grain(A, (ng[wi][1] + 6, by0 + 6, ng[wi + 1][0] - 6, by1 - 6))
ck('c-taken: grain restored on the screen (background %.1f, strokes %.1f); notice box grain %.1f left as is' % (g_bg, g_st, g_nb), g_bg < 3 and g_st > 3 and g_nb < 3)
CHANGED = []
for b in (RB[2][0], RB[2][1], RB[3][0], RB[3][1], abox, new_v, new_a, (lab4[0] + dxr, lab4[1] + dy, lab4[2] + dxr, lab4[3] + dy), (num[0] + dxr, num[1] + dy, num[2] + dxr, num[3] + dy)):
    CHANGED.append([int(b[0]) - 8, int(b[1]) - 8, int(b[2]) + 8, int(b[3]) + 8])
CHANGED.append([int(t0) - 6, int(by0) + 1, int(t1) + 6, int(by1) - 1])
E_ = np.zeros(A.shape[:2], bool)
for b in CHANGED: E_[b[1]:b[3], b[0]:b[2]] = True
ck('c-taken: unchanged outside the edited rows, action line and notice text (%d px changed outside)' % int((np.abs(F - A).max(axis=2) > 0.5)[~E_].sum()), not (np.abs(F - A).max(axis=2) > 0.5)[~E_].any())
er = F[RB[3][0][1] - 2:RB[3][1][3] + 2, RB[3][0][0] - 2:RB[3][1][2] + 2]; ck('c-taken: the old row 4 is empty screen (max L %.0f)' % er.mean(axis=2).max(), er.mean(axis=2).max() < 60)
save('c-taken', '1080', F, {'from': 'c-console-1080.png', 'how': 'after 接手: 执行者 row removed, 右推进 moved up with 「0% · 」 moved and 「已隔离」 re-lettered; action 「接通应急旁路」; notice text 「已接手抢修。」',
                            'changed': CHANGED, 'grain': {'screen': round(g_bg, 2), 'strokes': round(g_st, 2), 'seed': 364},
                            'fits': {k_: {'face': f_['face'], 'px': round(f_['px'], 2), 'tracking': round(float(f_['tr']), 2), 'blur': f_['sg'], 'res': round(f_['res'], 3)}
                                     for k_, f_ in (('value', fit_v), ('action', fit_a), ('notice', fit_n))}})
save('c-taken', '720', scaled(F), {'from': 'c-taken-1080.png', 'how': 'the 1080 derivation scaled to 1280 × 720 (Lanczos)'})
# ---------------------------------------------------------------- hot areas of the 派人档 frames (the MAIN343 / MAIN359 boxes of the same layout, checked here)
H3 = json.load(open(os.path.join(K, 'staging-main343', 'data', 'return-supply-states.json'), encoding='utf-8'))['hot']
H9 = json.load(open(os.path.join(K, 'staging-main359', 'data', 'merge.json'), encoding='utf-8'))['hot']
def amber(A): return (np.abs(A[..., 0] - 255) < 40) & (A[..., 1] > 120) & (A[..., 1] < 200) & (A[..., 2] < 110)
for t in ('1080', '720'):
    h = H3[t]; s1, s2, s3 = h['drive-damaged']['helm'], h['yard-quote']['yardConfirm'], h['yard-quote']['own']; s = int(t) / 1080.0; F2 = h['drive-patched']['f2']
    dev = [int(round(v * s)) for v in (606, 752, 1316, 802)]
    HOT = {'c-equipped': {'act:dispatch': s2, 'act:self': s1}, 'c-arrived': {'act:authorize': s3, 'act:cancel': s2, 'act:self': s1}, 'c-bypass': {'act:takeover': s1},
           'c-patched': {'tab:F2': F2}, 'c-stopover': {'act:resume': s1}, 'c-console': {'dev:1': dev}, 'c-taken': {'dev:1': dev},
           'c-ledger': {'hist': H9[t]['hv-history']['hist']}, 'c-history': {'hist': H9[t]['hv-history']['hist']}}
    def amb(n, b): return float(amber(I[t][n][b[1] + 3:b[3] - 3, b[0] + 3:b[2] - 3]).mean())
    for n, k_ in (('c-equipped', 'act:dispatch'), ('c-arrived', 'act:authorize'), ('c-stopover', 'act:resume')):
        ck('%s %s: %s sits on the amber primary (%.2f)' % (t, n, k_, amb(n, HOT[n][k_])), amb(n, HOT[n][k_]) > 0.5)
    for n, k_ in (('c-equipped', 'act:self'), ('c-arrived', 'act:cancel'), ('c-arrived', 'act:self'), ('c-bypass', 'act:takeover')):
        b = HOT[n][k_]; reg = I[t][n][b[1]:b[3], b[0]:b[2]].mean(axis=2)
        ck('%s %s: %s is a grey bench button (amber %.2f, edge contrast %.0f)' % (t, n, k_, amb(n, b), reg.max() - np.median(reg)), amb(n, b) < 0.02 and reg.max() - np.median(reg) > 40)
    for n in ('c-console', 'c-taken'):
        b = HOT[n]['dev:1']; reg = I[t][n][b[1]:b[3], b[0]:b[2]].mean(axis=2)
        ck('%s %s: device action line inside the screen with its label (bright %.3f, dark %.2f)' % (t, n, (reg > 150).mean(), (reg < 40).mean()), (reg > 150).mean() > 0.02 and (reg < 40).mean() > 0.6)
    def bordered(n, x0, x1, y0, y1):
        A_ = I[t][n].mean(axis=2)[:, int(x0 * s):int(x1 * s)]; mn, sd = A_.mean(axis=1), A_.std(axis=1)
        return [y for y in range(int(y0 * s), int(y1 * s)) if sd[y] < 6 and mn[y] > mn[y - 3] + 4 and mn[y] > mn[y + 3] + 4]
    for n in ('c-ledger', 'c-history'):
        b = HOT[n]['hist']; e = bordered(n, 1300, 1820, b[1] / s - 14, b[3] / s + 14)
        ck('%s %s: hist sits on the bordered row %s (hot %d-%d)' % (t, n, e, b[1], b[3]), len(e) >= 2 and abs(e[0] - b[1]) <= 3 * s + 1 and abs(e[-1] - b[3]) <= 3 * s + 1)
    F2b = HOT['c-patched']['tab:F2']; ck('%s c-patched: 靠港 F2 tab hot on the tab strip' % t, F2b[1] < 80 * s)
    for n, hb in HOT.items(): ck('%s %s: hot areas inside the frame' % (t, n), all(0 <= b[0] < b[2] <= 1920 * s and 0 <= b[1] < b[3] <= int(t) for b in hb.values()))
    OUT['hot'][t].update(HOT)
res = {'checks': len(run), 'passed': all(run.values()), 'run': run}
json.dump(OUT, open(os.path.join(W, 'data', 'r4.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
json.dump(res, open(os.path.join(W, 'r4-check.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('R4 checks', len(run), 'passed', res['passed']); [print('  FAIL', k_) for k_, v_ in run.items() if not v_]
